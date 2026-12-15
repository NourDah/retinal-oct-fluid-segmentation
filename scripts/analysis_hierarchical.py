# -*- coding: utf-8 -*-
r"""A hierarchical bootstrap of the architectural comparison.

WHAT THIS IS FOR
----------------
The referee report of 4 November 2026 objects that the project's intervals
resample fold-level numbers as if they were independent. For the
architectural comparison `analysis_arms.py` resamples ten paired
per-patient differences as whole units, which treats each patient's pooled
Dice as a single observation with no internal variability of its own. It
is not: it is one ratio estimated from that patient's eleven annotated
B-scans. Ignoring that level understates the interval.

This resamples both levels -- patients, then slices within each drawn
patient -- so that both sources of sampling variation enter the interval.

WHAT IT DOES NOT FIX
--------------------
It addresses one of the two dependences, not both. The slice level is now
resampled; the overlap between folds is not. The outer folds still reuse
substantially overlapping development cohorts -- eight patients for gradient
training and one separate patient for inner validation in each fit -- and no
resampling of the stored predictions can undo that, because the predictions were produced by models
that had already shared their training data. Removing that dependence
needs the fits run again under a resampling scheme, which is a different
and much larger experiment. So the interval this produces is better than
the flat one and still not a confirmatory interval.

WHAT IT IS NOT FOR
------------------
It is a post hoc sensitivity analysis, run after the results were visible,
and it is reported beside the pre-specified interval of `analysis_arms.py`
and never instead of it. It cannot change a hypothesis verdict: every
architectural contrast already contains zero, and a wider interval leaves
it containing zero.

It also says nothing about H4. The ten evaluation fits saved no per-slice
output -- `leakage_experiment.py` writes none and `results/leakage_2D.json`
records four aggregate Dice figures per run -- so H4's hierarchical
interval cannot be computed without running those ten fits again. The
widening measured here must not be carried across to it. A factor measured
on one experiment does not transfer to another, which is the referee's own
objection to the "nine times" ratio.

THE PROCEDURE, FIXED BEFORE IT WAS RUN
--------------------------------------
1. Every retained prediction is reduced to three integer counts per slice
   for the IRF class: the intersection with the reference annotation, the
   predicted area and the annotated area. Pooled Dice over any set of
   slices is then 2*sum(inter) / (sum(pred) + sum(gold)), which is what
   `utils.metrics.pooled_dice` computes, accumulated before dividing.
2. Draw ten patients with replacement from the ten.
3. For each drawn patient draw eleven slices with replacement from its
   eleven. The SAME slice draw is used for every arm and every seed, so
   the comparison stays paired on exactly the slices drawn; resampling
   each arm separately would add a difference that is not in the data.
4. Pooled Dice per arm and seed over the drawn slices; the three seeds
   averaged arithmetically, as the frozen plan averages them; the two arms
   differenced; the ten drawn patients averaged.
5. Ten thousand resamples at a seed fixed in this file, and a percentile
   interval. The seed is not an argument, so no interval can be chosen by
   trying seeds.

A drawn slice set in which the IRF class is absent from both prediction
and annotation leaves pooled Dice undefined. The protocol excludes such a
patient and reports the exclusion as a count rather than scoring it 1.0,
so that drawn patient contributes no difference to that resample and the
count is reported.

    .venv/Scripts/python.exe scripts/analysis_hierarchical.py
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training import protocol  # noqa: E402

RESAMPLES = 10_000
# Fixed here, not passed in, and the same seed analysis_arms.py used, so
# this is the same draw asked a harder question rather than a new search.
BOOTSTRAP_SEED = 20261017
IRF = 1                      # background is class 0 and is excluded

PRED_DIR = Path("results/predictions")
ARMS_JSON = Path("results/analysis_arms.json")
OUT = Path("results/analysis_hierarchical.json")


def counts_for(arm: str, seed: int, fold: int) -> tuple[str, np.ndarray]:
    """(patient, [n_slices, 3]) of (intersection, predicted, annotated)."""
    path = PRED_DIR / f"{arm.replace(':', '_')}_s{seed}_f{fold}.npz"
    with np.load(path) as d:
        pred, gold = d["pred"] == IRF, d["target"] == IRF
        volumes = set(str(v) for v in d["volume_id"])
        if len(volumes) != 1:
            raise SystemExit(f"{path.name} holds {len(volumes)} patients")
        axes = tuple(range(1, pred.ndim))
        return volumes.pop(), np.stack([
            (pred & gold).sum(axis=axes),
            pred.sum(axis=axes),
            gold.sum(axis=axes)], axis=1).astype(np.int64)


def load_counts() -> tuple[list[str], dict]:
    """{arm: {patient: {seed: [n_slices, 3]}}}, and the patient order."""
    arms = sorted({p.name.rsplit("_s", 1)[0].replace("_", ":", 1)
                   for p in PRED_DIR.glob("*.npz")})
    table: dict = {}
    order: list[str] = []
    for arm in arms:
        table[arm] = {}
        for seed in protocol.SEEDS:
            for fold in range(10):
                patient, c = counts_for(arm, seed, fold)
                table[arm].setdefault(patient, {})[seed] = c
                if patient not in order:
                    order.append(patient)
    return sorted(order), table


def span(d: dict) -> str:
    return f"[{d['ci_lower']:+.4f}, {d['ci_upper']:+.4f}]"


def pooled(c: np.ndarray) -> float | None:
    """2*sum(inter) / (sum(pred) + sum(gold)); None when the class is absent."""
    inter, pred, gold = c.sum(axis=0)
    denom = pred + gold
    return None if denom == 0 else float(2 * inter / denom)


def difference(table: dict, arm_a: str, arm_b: str, patient: str,
               take: np.ndarray) -> float | None:
    """Mean-over-seeds pooled Dice of arm_a minus arm_b on the drawn slices."""
    values = []
    for arm in (arm_a, arm_b):
        per_seed = []
        for seed in protocol.SEEDS:
            v = pooled(table[arm][patient][seed][take])
            if v is None:
                return None
            per_seed.append(v)
        values.append(sum(per_seed) / len(per_seed))
    return values[0] - values[1]


def hierarchical(table: dict, patients: list[str], arm_a: str, arm_b: str,
                 resamples: int, seed: int, alpha: float = 0.05) -> dict:
    rng = np.random.default_rng(seed)
    n = len(patients)
    n_slices = {p: len(table[arm_a][p][protocol.SEEDS[0]]) for p in patients}

    point_parts = [difference(table, arm_a, arm_b, p,
                              np.arange(n_slices[p])) for p in patients]
    if any(v is None for v in point_parts):
        raise SystemExit("a patient has no IRF at all in either arm")
    point = float(np.mean(point_parts))

    stats = np.empty(resamples)
    undefined = 0
    for r in range(resamples):
        drawn = rng.integers(0, n, size=n)
        diffs = []
        for i in drawn:
            p = patients[i]
            take = rng.integers(0, n_slices[p], size=n_slices[p])
            d = difference(table, arm_a, arm_b, p, take)
            if d is None:
                undefined += 1
            else:
                diffs.append(d)
        stats[r] = np.mean(diffs) if diffs else np.nan
    good = stats[~np.isnan(stats)]
    lo, hi = np.percentile(good, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return {
        "point": point,
        "ci_lower": float(lo),
        "ci_upper": float(hi),
        "method": "hierarchical percentile: patients, then slices within",
        "resamples": resamples,
        "n_patients": n,
        "slices_per_patient": sorted(set(n_slices.values())),
        "resamples_used": int(good.size),
        "patient_draws_with_the_class_absent": undefined,
        "excludes_zero": bool(lo > 0 or hi < 0),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--resamples", type=int, default=RESAMPLES)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()

    # results/predictions/ is withheld from the public release: its targets
    # are the Duke grader annotations, which may not be redistributed. Say
    # so plainly. Without this the script died inside numpy with
    # "IndexError: index -1 is out of bounds for axis 0 with size 0", which
    # tells someone who downloaded the release nothing at all.
    if not PRED_DIR.is_dir() or not list(PRED_DIR.glob("*.npz")):
        raise SystemExit(
            f"no saved predictions in {PRED_DIR}.\n"
            "These are not part of the public release -- a prediction array "
            "is paired with\nthe reference mask it was scored against, and "
            "releasing the pair would\nredistribute the Duke annotations. "
            "They are available from the corresponding\nauthor, or "
            "regenerate them with:\n"
            "  .venv/Scripts/python.exe scripts/crossval_cli.py "
            "--save-predictions\n"
            "which needs the imaging data. The result this script writes, "
            f"{OUT}, is\nin the release already.")

    patients, table = load_counts()
    flat = json.loads(ARMS_JSON.read_text(encoding="utf-8"))["comparisons"]

    record = {
        "purpose": "Post hoc sensitivity analysis requested by the review of "
                   "4 November 2026. Reported beside the pre-specified "
                   "interval of analysis_arms.py, never instead of it, and "
                   "not transferable to H4, whose fits saved no per-slice "
                   "output.",
        "addresses": "Sampling variation within a patient, which the flat "
                     "bootstrap ignores by treating each patient's pooled "
                     "Dice as one observation.",
        "does_not_address": "The overlap between folds. The outer folds "
                            "reuse substantially overlapping development "
                            "cohorts: each fit uses eight patients for "
                            "gradient training and one separate patient "
                            "for inner validation, so predictions from "
                            "different folds are statistically dependent "
                            "even though their held-out test patients "
                            "differ, "
                            "and no resampling of stored predictions can undo "
                            "that. These intervals are wider and still not "
                            "confirmatory.",
        "bootstrap_seed": BOOTSTRAP_SEED,
        "resamples": args.resamples,
        "patients": patients,
        "comparisons": {},
    }

    print(f"{'comparison':32} {'point':>9} {'flat 95%':>21} "
          f"{'hierarchical 95%':>21} {'wider':>7}")
    for name, flat_rec in flat.items():
        # analysis_arms.py keys each comparison f"{arm_b} minus {arm_a}" and
        # forms the difference that way round, so arm_b leads here too. The
        # point estimates are compared below and a mismatch stops the run,
        # because a silent sign flip is exactly what this ordering invites.
        h = hierarchical(table, patients, flat_rec["arm_b"],
                         flat_rec["arm_a"], args.resamples, BOOTSTRAP_SEED)
        f = flat_rec["mean_difference"]
        fw = f["ci_upper"] - f["ci_lower"]
        hw = h["ci_upper"] - h["ci_lower"]
        h["flat_interval"] = {"ci_lower": f["ci_lower"],
                              "ci_upper": f["ci_upper"],
                              "width": fw}
        h["width"] = hw
        h["width_ratio"] = hw / fw
        if abs(h["point"] - f["point"]) > 5e-4:
            raise SystemExit(
                f"{name}: this analysis puts the point estimate at "
                f"{h['point']:+.6f} and analysis_arms.py at {f['point']:+.6f}. "
                f"They are computed from the same predictions and must agree; "
                f"a difference of this size means the arms are differenced "
                f"the wrong way round or the wrong slices are being pooled.")
        record["comparisons"][name] = h
        print(f"{name:32} {h['point']:+9.4f} {span(f):>21} "
              f"{span(h):>21} {hw / fw:6.2f}x")

    args.out.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    still = [n for n, h in record["comparisons"].items() if h["excludes_zero"]]
    print()
    print(f"  intervals excluding zero after widening: {still or 'none'}")
    print(f"  wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
