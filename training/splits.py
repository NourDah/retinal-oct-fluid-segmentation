"""Leakage-safe dataset splitting.

THE PROBLEM THIS SOLVES
-----------------------
A 2D OCT dataset is a list of *slices*, not of patients. Splitting it with
``torch.utils.data.random_split`` scatters B-scans from the same volume
across train and validation, and adjacent B-scans are near-duplicates: they
are microns apart and the same fluid pocket appears on both. The model is
then validated on images it has effectively already seen, and validation
Dice measures memorisation rather than generalisation.

The distortion is not uniform across architectures, which is what makes it
dangerous for a dimensional comparison. A 2.5D model consumes 2K+1
neighbouring slices as input, so validating it on slice N feeds it slices
N-K..N+K -- most of which are training slices. A 2D model sees only the
slice under test. Slice-level splitting therefore inflates 2.5D more than
2D, manufacturing exactly the advantage a 2D-vs-2.5D hypothesis sets out to
measure.

THE RULE
--------
Every slice from one patient goes wholly into train or wholly into
validation. Never both. Splitting happens over *groups*, and items follow
their group.

GROUPS AND STRATA
-----------------
By default each volume is its own group. That is correct only when one
patient contributes one volume -- if a patient has both eyes, or repeat
visits, in the dataset, grouping by volume still leaks at patient level.
Supply a ``groups.json`` in the dataset root to group properly:

    {
      "volume_0001": {"patient_id": "p003", "vendor": "Cirrus"},
      "volume_0002": {"patient_id": "p003", "vendor": "Cirrus"},
      "volume_0003": {"patient_id": "p004", "vendor": "Topcon"}
    }

Both keys are optional. ``patient_id`` defines the grouping unit;
``vendor`` defines a stratum so device balance is preserved across the
split, which matters when device shift is itself under study.
"""
from __future__ import annotations

import json
import math
import random
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Sequence, Tuple

from torch.utils.data import Dataset, Subset

GROUPS_FILENAME = "groups.json"


class LeakageError(RuntimeError):
    """Raised when a group would appear on both sides of a split."""


@dataclass
class SplitReport:
    """What the split did, recorded so it can be audited and reproduced."""

    n_items_train: int
    n_items_val: int
    n_groups_train: int
    n_groups_val: int
    grouping_unit: str                      # "patient_id" or "volume"
    stratified_by: Optional[str]            # "vendor" or None
    seed: int
    train_groups: List[str] = field(default_factory=list)
    val_groups: List[str] = field(default_factory=list)
    strata: Dict[str, Dict[str, int]] = field(default_factory=dict)
    # Set only by grouped_kfold; None for a single split.
    fold: Optional[int] = None
    n_folds: Optional[int] = None
    # Set only by grouped_nested_kfold. `val_groups` then holds the OUTER
    # held-out group -- the one scored -- and these hold the inner group used
    # for early stopping and checkpoint selection. Keeping the outer group in
    # `val_groups` means every existing reader still reports the scored group.
    inner_val_groups: List[str] = field(default_factory=list)
    n_items_inner_val: Optional[int] = None

    def as_dict(self) -> Dict:
        return {
            **({"fold": self.fold, "n_folds": self.n_folds}
               if self.fold is not None else {}),
            "n_items_train": self.n_items_train,
            "n_items_val": self.n_items_val,
            "n_groups_train": self.n_groups_train,
            "n_groups_val": self.n_groups_val,
            "grouping_unit": self.grouping_unit,
            "stratified_by": self.stratified_by,
            "seed": self.seed,
            "train_groups": self.train_groups,
            "val_groups": self.val_groups,
            **({"inner_val_groups": self.inner_val_groups,
                "n_items_inner_val": self.n_items_inner_val}
               if self.inner_val_groups else {}),
            "strata": self.strata,
        }


def load_group_metadata(root: Path) -> Dict[str, Dict]:
    """Read ``groups.json`` from the dataset root, or return {} if absent.

    Absence is not an error -- the synthetic demo dataset has one volume per
    notional patient -- but it does mean grouping falls back to volume level,
    which is only safe under that assumption.
    """
    path = Path(root) / GROUPS_FILENAME
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a JSON object keyed by volume id.")
    return data


def item_volume_ids(dataset: Dataset) -> List[str]:
    """Volume id for each dataset item, in item order.

    Every dataset in training/datasets.py exposes the volume for each item;
    this normalises across their differing internal layouts so the split
    logic does not need to know which mode it is working with.
    """
    # 2D: index entries are (volume, slice_idx)
    # 2.5D: index entries are (volume, center_idx, n_slices)
    index = getattr(dataset, "index", None)
    if index is not None:
        return [entry[0] for entry in index]

    # 3D: one item per volume
    volumes = getattr(dataset, "volumes", None)
    if volumes is not None:
        return list(volumes)

    raise TypeError(
        f"{type(dataset).__name__} exposes neither .index nor .volumes, so its "
        f"items cannot be attributed to volumes and it cannot be split safely."
    )


def _resolve_groups(volume_ids: Sequence[str], metadata: Dict[str, Dict]) -> Tuple[List[str], str]:
    """Map each item's volume to its grouping key.

    Returns ``(group_per_item, grouping_unit)``. Uses patient_id when the
    metadata supplies it for every volume; falls back to the volume id
    otherwise. A partial mapping is rejected rather than silently mixing
    units, since that would leak for exactly the volumes left unmapped.
    """
    if not metadata:
        return list(volume_ids), "volume"

    unique = sorted(set(volume_ids))
    with_patient = [v for v in unique if metadata.get(v, {}).get("patient_id")]

    if not with_patient:
        return list(volume_ids), "volume"

    if len(with_patient) != len(unique):
        missing = sorted(set(unique) - set(with_patient))
        raise ValueError(
            f"groups.json defines patient_id for {len(with_patient)} of {len(unique)} "
            f"volumes. Partial grouping would leak for the rest. Missing: "
            f"{missing[:5]}{' ...' if len(missing) > 5 else ''}"
        )

    return [metadata[v]["patient_id"] for v in volume_ids], "patient_id"


def _resolve_strata(volume_ids: Sequence[str], groups: Sequence[str],
                     metadata: Dict[str, Dict]) -> Tuple[Optional[Dict[str, str]], Optional[str]]:
    """Map each group to a stratum (vendor), when the metadata provides one.

    A group spanning two vendors is an error: it would make the stratum
    assignment ambiguous, and in practice means the grouping unit is wrong.
    """
    if not metadata:
        return None, None

    group_vendor: Dict[str, str] = {}
    for volume, group in zip(volume_ids, groups):
        vendor = metadata.get(volume, {}).get("vendor")
        if not vendor:
            return None, None
        existing = group_vendor.setdefault(group, vendor)
        if existing != vendor:
            raise ValueError(
                f"Group {group!r} spans vendors {existing!r} and {vendor!r}. "
                f"A grouping unit cannot belong to two strata."
            )
    return group_vendor, "vendor"


def grouped_split(
    dataset: Dataset,
    val_frac: float = 0.2,
    seed: int = 42,
    root: Optional[Path] = None,
    metadata: Optional[Dict[str, Dict]] = None,
) -> Tuple[Subset, Optional[Subset], SplitReport]:
    """Split a dataset without letting any group cross the boundary.

    Groups -- not items -- are shuffled and dealt out, so every slice from a
    patient lands on one side. When vendor metadata is available the split is
    stratified, so each device is represented in validation in roughly the
    proportion it appears in the data.

    Args:
        dataset: any dataset from training/datasets.py.
        val_frac: target fraction of GROUPS held out (not items -- groups
            differ in size, so the item split will not match exactly).
        seed: shuffling seed; recorded in the report for reproducibility.
        root: dataset root, used to find groups.json.
        metadata: pre-loaded group metadata, overriding ``root``.

    Returns:
        ``(train_subset, val_subset, report)``. ``val_subset`` is None when
        there are too few groups to hold any out.

    Raises:
        LeakageError: if the resulting split shares a group. This should be
            impossible by construction; the check exists so that a future
            refactor cannot reintroduce leakage silently.
    """
    if not 0.0 <= val_frac < 1.0:
        raise ValueError(f"val_frac must be in [0, 1), got {val_frac}")

    if metadata is None:
        metadata = load_group_metadata(root) if root is not None else {}

    volume_ids = item_volume_ids(dataset)
    groups, grouping_unit = _resolve_groups(volume_ids, metadata)
    group_vendor, stratified_by = _resolve_strata(volume_ids, groups, metadata)

    items_by_group: Dict[str, List[int]] = defaultdict(list)
    for idx, group in enumerate(groups):
        items_by_group[group].append(idx)

    unique_groups = sorted(items_by_group)
    rng = random.Random(seed)

    # Too few groups to hold any out without emptying training.
    if val_frac == 0.0 or len(unique_groups) < 2:
        report = SplitReport(
            n_items_train=len(dataset), n_items_val=0,
            n_groups_train=len(unique_groups), n_groups_val=0,
            grouping_unit=grouping_unit, stratified_by=stratified_by, seed=seed,
            train_groups=unique_groups, val_groups=[],
        )
        return Subset(dataset, list(range(len(dataset)))), None, report

    # Deal groups out per stratum so device balance survives the split.
    if group_vendor:
        strata: Dict[str, List[str]] = defaultdict(list)
        for group in unique_groups:
            strata[group_vendor[group]].append(group)
    else:
        strata = {"_all": list(unique_groups)}

    val_groups: List[str] = []
    strata_report: Dict[str, Dict[str, int]] = {}
    for stratum, members in sorted(strata.items()):
        shuffled = sorted(members)
        rng.shuffle(shuffled)
        # At least one group per stratum in validation, but never all of them.
        n_val = min(max(1, round(len(shuffled) * val_frac)), len(shuffled) - 1) \
            if len(shuffled) >= 2 else 0
        val_groups.extend(shuffled[:n_val])
        strata_report[stratum] = {"groups": len(shuffled), "val_groups": n_val}

    val_set = set(val_groups)
    train_groups = [g for g in unique_groups if g not in val_set]

    if not train_groups:
        raise ValueError(
            f"val_frac={val_frac} would leave no training groups "
            f"({len(unique_groups)} group(s) available)."
        )

    train_idx = [i for g in train_groups for i in items_by_group[g]]
    val_idx = [i for g in val_groups for i in items_by_group[g]]

    _assert_disjoint(groups, train_idx, val_idx)

    report = SplitReport(
        n_items_train=len(train_idx), n_items_val=len(val_idx),
        n_groups_train=len(train_groups), n_groups_val=len(val_groups),
        grouping_unit=grouping_unit, stratified_by=stratified_by, seed=seed,
        train_groups=sorted(train_groups), val_groups=sorted(val_groups),
        strata=strata_report,
    )
    return Subset(dataset, sorted(train_idx)), Subset(dataset, sorted(val_idx)), report


def grouped_kfold(
    dataset: Dataset,
    n_folds: Optional[int] = None,
    seed: int = 42,
    root: Optional[Path] = None,
    metadata: Optional[Dict[str, Dict]] = None,
) -> Iterator[Tuple[Subset, Subset, SplitReport]]:
    """Yield ``(train, val, report)`` once per cross-validation fold.

    Groups -- not items -- are dealt into folds, so a patient's slices sit
    wholly inside the validation fold or wholly outside it, exactly as in
    ``grouped_split``. ``n_folds=None`` means leave-one-group-out: as many
    folds as there are groups.

    Cross-validation is what makes a small dataset usable. Duke DME has ten
    patients; a single 80/20 split validates on two of them, and a Dice
    computed over two patients is too unstable to compare architectures
    with. Leave-one-out uses every patient as validation exactly once, and
    produces one paired observation per patient per arm -- which is the
    input a Wilcoxon signed-rank test needs.

    Raises:
        LeakageError: if any fold shares a group across the boundary.
        ValueError: if there are fewer than two groups, or n_folds exceeds
            the number of groups.
    """
    if metadata is None:
        metadata = load_group_metadata(root) if root is not None else {}

    volume_ids = item_volume_ids(dataset)
    groups, grouping_unit = _resolve_groups(volume_ids, metadata)
    group_vendor, stratified_by = _resolve_strata(volume_ids, groups, metadata)

    items_by_group: Dict[str, List[int]] = defaultdict(list)
    for idx, group in enumerate(groups):
        items_by_group[group].append(idx)

    unique_groups = sorted(items_by_group)
    if len(unique_groups) < 2:
        raise ValueError(
            f"Cross-validation needs at least 2 {grouping_unit}s, found "
            f"{len(unique_groups)}. Use grouped_split for a single split."
        )

    if n_folds is None:
        n_folds = len(unique_groups)          # leave-one-group-out
    if not 2 <= n_folds <= len(unique_groups):
        raise ValueError(
            f"n_folds must be between 2 and the number of {grouping_unit}s "
            f"({len(unique_groups)}), got {n_folds}."
        )

    # Shuffle once, then deal round-robin. Round-robin keeps fold sizes within
    # one group of each other even when n_folds does not divide the groups
    # evenly, so no fold is left with a markedly smaller validation set.
    shuffled = list(unique_groups)
    random.Random(seed).shuffle(shuffled)
    fold_groups: List[List[str]] = [[] for _ in range(n_folds)]
    for position, group in enumerate(shuffled):
        fold_groups[position % n_folds].append(group)

    for fold_idx, val_groups in enumerate(fold_groups):
        val_set = set(val_groups)
        train_groups = [g for g in unique_groups if g not in val_set]

        train_idx = [i for g in train_groups for i in items_by_group[g]]
        val_idx = [i for g in val_groups for i in items_by_group[g]]

        _assert_disjoint(groups, train_idx, val_idx)

        if group_vendor:
            strata_report = {}
            for group in unique_groups:
                stratum = group_vendor[group]
                entry = strata_report.setdefault(stratum, {"groups": 0, "val_groups": 0})
                entry["groups"] += 1
                if group in val_set:
                    entry["val_groups"] += 1
        else:
            strata_report = {"_all": {"groups": len(unique_groups),
                                      "val_groups": len(val_groups)}}

        report = SplitReport(
            n_items_train=len(train_idx), n_items_val=len(val_idx),
            n_groups_train=len(train_groups), n_groups_val=len(val_groups),
            grouping_unit=grouping_unit, stratified_by=stratified_by, seed=seed,
            train_groups=sorted(train_groups), val_groups=sorted(val_groups),
            strata=strata_report, fold=fold_idx, n_folds=n_folds,
        )
        yield Subset(dataset, sorted(train_idx)), Subset(dataset, sorted(val_idx)), report


def _assert_disjoint(groups: Sequence[str], train_idx: Sequence[int],
                      val_idx: Sequence[int]) -> None:
    """Fail loudly if any group appears on both sides.

    Unreachable if ``grouped_split`` is correct. It is kept as a hard
    postcondition because leakage is silent at runtime and only shows up as
    an implausibly good validation score, which is far too late to catch it.
    """
    train_groups = {groups[i] for i in train_idx}
    val_groups = {groups[i] for i in val_idx}
    shared = train_groups & val_groups
    if shared:
        raise LeakageError(
            f"{len(shared)} group(s) appear in both train and validation: "
            f"{sorted(shared)[:5]}. This is data leakage and any metric "
            f"computed from this split would be invalid."
        )


def describe_split(report: SplitReport) -> str:
    """One-line summary for logs and job messages."""
    stratum = f", stratified by {report.stratified_by}" if report.stratified_by else ""
    return (
        f"{report.n_items_train} train / {report.n_items_val} val items from "
        f"{report.n_groups_train} / {report.n_groups_val} {report.grouping_unit}s"
        f"{stratum} (seed {report.seed})"
    )


def grouped_nested_kfold(
    dataset: Dataset,
    n_folds: Optional[int] = None,
    seed: int = 42,
    root: Optional[Path] = None,
    metadata: Optional[Dict[str, Dict]] = None,
) -> Iterator[Tuple[Subset, Subset, Subset, SplitReport]]:
    """Yield ``(train, inner_val, test, report)`` once per outer fold.

    WHY THIS EXISTS, AND WHAT WAS WRONG WITH grouped_kfold FOR THIS PURPOSE
    ----------------------------------------------------------------------
    ``grouped_kfold`` yields one held-out group per fold and nothing else, so
    a caller that wants both an early-stopping signal and a score has only
    that one group to get them from. That is exactly what the cross-validation
    driver was doing: patience was counted on the held-out patient's Dice, the
    best checkpoint was chosen by the held-out patient's Dice, and then the
    held-out patient's Dice was reported as the result.

    That is a leak, and not a subtle one. Early stopping selects the epoch
    that scores best on the signal it watches; if that signal is the test
    patient, the reported score is a maximum over epochs taken on the very
    data it is meant to estimate generalisation to. The number is biased
    upward by an amount that grows with the epoch budget, and it is biased
    upward MORE for an arm whose validation curve fluctuates more across
    epochs -- which is exactly the comparison the thesis is making. No
    patient-level disjointness check catches it, because no patient crosses
    any boundary: the leak runs through the stopping rule, not through the
    data.

    The supervisor's Gate 4 item 7 states the requirement plainly -- the
    held-out patient must not influence class weights, early stopping,
    hyperparameter choice or checkpoint selection. This function is what
    makes that true.

    HOW THE INNER GROUP IS CHOSEN
    -----------------------------
    One of the remaining groups is carved out as inner validation, chosen
    deterministically from ``seed`` and the fold index so the whole design
    re-derives from the recorded seed. On Duke each fold becomes 8 train /
    1 inner-validation / 1 test instead of 9 train / 1 test.

    Losing a patient from training is the price, and it is the right one to
    pay: an eighth less training data costs a little accuracy in both arms
    alike, whereas the leak costs an unknown amount unequally. The run count
    does not change -- still one fit per (arm, seed, fold).

    Class weights must be computed on ``train`` alone. The returned ``train``
    subset already excludes both the inner and the outer group, so a caller
    that passes it to ``compute_class_weights`` satisfies that automatically.

    Raises:
        LeakageError: if any group appears in more than one of the three sets.
        ValueError: if there are fewer than three groups -- nesting needs
            something left to train on once the inner and outer groups are
            removed.
    """
    if metadata is None:
        metadata = load_group_metadata(root) if root is not None else {}

    volume_ids = item_volume_ids(dataset)
    groups, grouping_unit = _resolve_groups(volume_ids, metadata)
    group_vendor, stratified_by = _resolve_strata(volume_ids, groups, metadata)

    items_by_group: Dict[str, List[int]] = defaultdict(list)
    for idx, group in enumerate(groups):
        items_by_group[group].append(idx)

    unique_groups = sorted(items_by_group)
    if len(unique_groups) < 3:
        raise ValueError(
            f"Nested cross-validation needs at least 3 {grouping_unit}s "
            f"(train, inner validation, test), found {len(unique_groups)}."
        )

    if n_folds is None:
        n_folds = len(unique_groups)
    if not 2 <= n_folds <= len(unique_groups):
        raise ValueError(
            f"n_folds must be between 2 and the number of {grouping_unit}s "
            f"({len(unique_groups)}), got {n_folds}."
        )

    shuffled = list(unique_groups)
    random.Random(seed).shuffle(shuffled)
    fold_groups: List[List[str]] = [[] for _ in range(n_folds)]
    for position, group in enumerate(shuffled):
        fold_groups[position % n_folds].append(group)

    for fold_idx, test_groups in enumerate(fold_groups):
        test_set = set(test_groups)
        remaining = [g for g in unique_groups if g not in test_set]

        # Rotate the inner group through the remaining ones, seeded from the
        # protocol seed and the fold index, so the choice is reproducible and
        # no single patient is always the one withheld from training.
        order = list(remaining)
        random.Random(f"{seed}:inner:{fold_idx}").shuffle(order)
        inner_val_groups = order[:1]
        inner_set = set(inner_val_groups)
        train_groups = [g for g in remaining if g not in inner_set]

        train_idx = [i for g in train_groups for i in items_by_group[g]]
        inner_idx = [i for g in inner_val_groups for i in items_by_group[g]]
        test_idx = [i for g in test_groups for i in items_by_group[g]]

        # Every pair must be disjoint, not merely train against test. An inner
        # group leaking into training would make early stopping watch data the
        # model had already fitted, which defeats the point of carving it out.
        _assert_disjoint(groups, train_idx, inner_idx)
        _assert_disjoint(groups, train_idx, test_idx)
        _assert_disjoint(groups, inner_idx, test_idx)

        if group_vendor:
            strata_report: Dict[str, Dict[str, int]] = {}
            for group in unique_groups:
                stratum = group_vendor[group]
                entry = strata_report.setdefault(stratum, {"groups": 0, "val_groups": 0})
                entry["groups"] += 1
                if group in test_set:
                    entry["val_groups"] += 1
        else:
            strata_report = {"_all": {"groups": len(unique_groups),
                                      "val_groups": len(test_groups)}}

        report = SplitReport(
            n_items_train=len(train_idx),
            # val_groups and n_items_val stay the OUTER held-out set: that is
            # what gets scored, and every existing reader of a SplitReport
            # means "the group this fold is scored on" by those fields.
            n_items_val=len(test_idx),
            n_groups_train=len(train_groups), n_groups_val=len(test_groups),
            grouping_unit=grouping_unit, stratified_by=stratified_by, seed=seed,
            train_groups=sorted(train_groups), val_groups=sorted(test_groups),
            strata=strata_report, fold=fold_idx, n_folds=n_folds,
            inner_val_groups=sorted(inner_val_groups),
            n_items_inner_val=len(inner_idx),
        )
        yield (Subset(dataset, sorted(train_idx)),
               Subset(dataset, sorted(inner_idx)),
               Subset(dataset, sorted(test_idx)),
               report)
