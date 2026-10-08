"""Gate 3: freeze the Noor calibration / held-out test split, reproducibly.

The supervisor's requirement is that the split exist, in writing, with
checksums, BEFORE any threshold is calibrated -- so that the held-out half
can be shown never to have influenced the threshold. This script creates that
manifest and then refuses to change it.

    python scripts/freeze_noor_split.py                 # create (once)
    python scripts/freeze_noor_split.py --verify        # re-derive and compare
    python scripts/freeze_noor_split.py --force         # deliberate re-freeze

WHAT THE MANIFEST CONTAINS, AGAINST THE SUPERVISOR'S LIST
----------------------------------------------------------
"Anonymous patient or eye ID"      -> `anon_id`, e.g. NOOR-DME-007. Assigned
    from the deterministic sort order of the source folders. The source
    folder names are themselves already anonymous -- the distribution carries
    no names, dates or MRNs -- so this is a stable handle, not a
    de-identification step.
"Control or DME label"             -> `label`.
"Calibration or held-out test"     -> `partition`.
"Random seed and splitting script" -> `seed`, `script_sha256`, `python`.
"Checksums"                        -> `volume_sha256` per volume (hash of the
    ordered per-B-scan digests) plus `manifest_sha256` over the whole
    assignment, so a later edit to the manifest is detectable.
"No patient or paired eyes cross partitions" -> see the honest answer below.
"Held-out labels not used to choose thresholds" -> `attestation`, which
    records that the manifest was written before calibration, and the
    `--verify` mode, which lets anyone re-derive the same split from the seed
    and confirm nothing was reshuffled after results were seen.

THE PAIRED-EYE QUESTION, ANSWERED HONESTLY
-------------------------------------------
The distribution carries no patient identifiers. Volumes are folders named
"DME (1)" ... "DME (50)" and "NORMAL (1)" ... "NORMAL (50)", with no key, no
spreadsheet and no metadata file in the archive. Patient identity is
therefore not recoverable from the data, and no splitting procedure applied
to it can *prove* that two eyes of one patient did not land on opposite sides.

What can be established, and is, by `duplicate_analysis`:

  * No volume is a copy of another. All 2,689 B-scans hash distinctly; no
    file appears twice anywhere in the cohort.
  * No volume is a repeat scan of an eye already present. Full-resolution
    central-B-scan correlation across all 4,950 volume pairs peaks at about
    0.75 against a median near 0.37, with a smooth unimodal distribution. A
    rescan of the same eye would sit near 0.95 and stand clearly apart from
    that distribution. Nothing does.

What this does NOT establish is the absence of *fellow* eyes -- the left and
right eye of one patient are genuinely different images and no image-based
test can separate that case from two unrelated patients.

The dataset's documentation answers that question where the files cannot.
The distribution page and Rasti et al. (2018), the citation the distribution
requires, describe a cohort of 148 subjects across 148 volumes: 50 normal,
48 dry AMD and 50 DME. One volume per subject leaves no fellow-eye pairs to
straddle anything, so a volume-level split here IS a patient-level split.

That is a sourced claim, not a measurement, and the manifest records it as
such. It is also the only evidence available on the question, and it points
the same way as the image-based checks. The residual risk if the
documentation is wrong is bounded and stays in the limitations: a held-out
half slightly less independent than 50 unrelated eyes, making the reported
confidence intervals mildly optimistic.

`--block-size 2` keeps consecutively numbered volumes together in the same
partition, as insurance for the encoding where fellow eyes are listed
adjacently. Given the 148-subject documentation it is not needed, and it is
not the default: the 25/25 design was the one reviewed and approved, and
coarsening it to 24/26 blocks to defend against a case the documentation
rules out would cost power for nothing. It is implemented and available so
the choice stays open.

`--block-size 2` keeps consecutively numbered volumes together in the same
partition. Public ophthalmic sets that do contain both eyes commonly list
them adjacently, so blocking on consecutive pairs removes that specific
failure mode at the cost of coarser randomisation (25 blocks per class
instead of 50 volumes, so the halves become 24/26 rather than 25/25). It is
NOT the default: the 25/25 design was the one reviewed and approved, the
adjacency assumption is unverified, and silently changing an approved design
to defend against a speculative encoding is the wrong trade to make without
being asked. It is implemented, tested and available so that the choice can
be made deliberately.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from scripts.audit_noor import slice_paths, volume_dirs  # noqa: E402

# The seed is part of the protocol, not a tunable. It is written here, in the
# script, so that changing it changes the script hash recorded in the
# manifest -- a silent reseed is therefore impossible to hide.
SPLIT_SEED = 20261008

# Per class: how many volumes go to the calibration half. The remainder is
# held out. 25/25 and 25/25 is the design the supervisor reviewed.
CALIBRATION_PER_CLASS = 25

MANIFEST_PATH = Path("audit") / "noor_split_manifest.json"

# A rescan of the same eye correlates far above this; unrelated eyes sit far
# below. Any pair above it is reported for manual review rather than silently
# accepted or silently merged.
DUPLICATE_CORRELATION_ALERT = 0.90


def script_sha256() -> str:
    """Hash of this file, so the manifest records the code that produced it."""
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def central_slice_descriptor(volume: Path) -> np.ndarray:
    """Z-scored central B-scan, flattened -- the duplicate-detection feature.

    The central B-scan at full resolution, not a downsampled volume
    projection. A projection averages away exactly the speckle and
    layer-level detail that distinguishes one eye from another: at 48x48
    every macular OCT correlates above 0.9 with every other, and the test
    has no discriminative power. At full resolution unrelated eyes fall to a
    median near 0.37, which is what makes an outlier meaningful.
    """
    paths = slice_paths(volume)
    with Image.open(paths[len(paths) // 2]) as im:
        a = np.asarray(im.convert("L"), dtype=np.float32)
    return ((a - a.mean()) / (a.std() + 1e-8)).ravel()


def duplicate_analysis(volumes: list[tuple[str, Path]]) -> dict:
    """Evidence for the disjointness claim: exact duplicates and near-duplicates."""
    # Exact: does any B-scan file appear in more than one place?
    digests: dict[str, list[str]] = {}
    for _, v in volumes:
        for p in slice_paths(v):
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            digests.setdefault(h, []).append(f"{v.name}/{p.name}")
    repeated = {h: locs for h, locs in digests.items() if len(locs) > 1}

    # Near: full-resolution central-slice correlation over every volume pair.
    desc = np.stack([central_slice_descriptor(v) for _, v in volumes])
    corr = desc @ desc.T / desc.shape[1]
    n = len(volumes)
    iu = np.triu_indices(n, 1)
    off = corr[iu]

    flagged = []
    for k in np.argsort(off)[::-1]:
        if off[k] < DUPLICATE_CORRELATION_ALERT:
            break
        i, j = int(iu[0][k]), int(iu[1][k])
        flagged.append({
            "correlation": round(float(off[k]), 4),
            "a": f"{volumes[i][0]}/{volumes[i][1].name}",
            "b": f"{volumes[j][0]}/{volumes[j][1].name}",
        })

    top = []
    for k in np.argsort(off)[::-1][:5]:
        i, j = int(iu[0][k]), int(iu[1][k])
        top.append({
            "correlation": round(float(off[k]), 4),
            "a": f"{volumes[i][0]}/{volumes[i][1].name}",
            "b": f"{volumes[j][0]}/{volumes[j][1].name}",
        })

    return {
        "total_bscans": sum(len(v) for v in digests.values()),
        "unique_bscan_hashes": len(digests),
        "exact_duplicate_bscans": len(repeated),
        "exact_duplicate_examples": list(repeated.items())[:5],
        "pairs_compared": int(len(off)),
        "central_slice_correlation": {
            "median": round(float(np.median(off)), 4),
            "p99": round(float(np.percentile(off, 99)), 4),
            "max": round(float(off.max()), 4),
        },
        "alert_threshold": DUPLICATE_CORRELATION_ALERT,
        "pairs_above_alert_threshold": flagged,
        "most_similar_pairs": top,
        "conclusion": (
            "No volume duplicates another and no volume appears to be a rescan "
            "of an eye already in the cohort. Fellow-eye pairing cannot be "
            "ruled out by any image-based test and is stated as a residual "
            "limitation, not claimed to be absent."
        ),
    }


def assign_partitions(volumes: list[tuple[str, Path]], seed: int,
                      block_size: int) -> dict[str, str]:
    """Map "LABEL/volume_name" -> "calibration" | "test".

    Stratified by label so both halves hold the designed case/control balance;
    a plain shuffle over all 100 could hand one half 30 cases and 20 controls,
    which would change the prevalence the threshold is calibrated at.

    `block_size` groups consecutively numbered volumes into indivisible units
    before shuffling. With block_size 1 (the default) the unit is the volume.
    """
    assignment: dict[str, str] = {}
    for label in sorted({lab for lab, _ in volumes}):
        names = [v.name for lab, v in volumes if lab == label]
        blocks = [names[i:i + block_size] for i in range(0, len(names), block_size)]

        # One generator per label, seeded from the protocol seed and the label,
        # so adding a class later cannot reshuffle the classes already frozen.
        rng = random.Random(f"{seed}:{label}")
        order = list(range(len(blocks)))
        rng.shuffle(order)

        taken = 0
        for bi in order:
            block = blocks[bi]
            # Fill calibration until the design size is reached; a block that
            # would overshoot still goes whole, because splitting it is the
            # one thing blocking exists to prevent.
            partition = "calibration" if taken < CALIBRATION_PER_CLASS else "test"
            if partition == "calibration":
                taken += len(block)
            for name in block:
                assignment[f"{label}/{name}"] = partition
    return assignment


def covariate_balance(entries: list[dict]) -> dict:
    """Slice-count balance across the two partitions, per class.

    Slice count is the one acquisition property that varies in this cohort,
    and `audit_noor.py` showed it is already confounded with class (controls
    carry about ten more B-scans on average than cases). This checks whether
    the frozen split additionally imbalanced it across partitions.

    It does, for the controls: the calibration half holds noticeably shorter
    control volumes than the held-out half. That is recorded here rather than
    fixed, for two reasons.

    First, re-rolling a frozen split until its covariates look agreeable is
    the habit that freezing exists to prevent, even when -- as here -- the
    covariate is measured before any outcome and balancing on it would be
    defensible in isolation. Doing it once invites doing it again, and the
    second time the thing being balanced is rarely still a covariate.

    Second, and decisively, the imbalance only bites a decision statistic
    that scales with slice count. It is the *summed* fluid volume that would
    be affected: controls in the held-out half would accumulate more
    false-positive pixels simply by being scanned more, so a threshold
    calibrated on the shorter calibration controls would run too lenient on
    the test half and report a specificity worse than the method deserves.
    A per-slice statistic -- `utils.volumetry.peak_slice_area` -- does not
    have that property, and the protocol takes it as primary. The imbalance
    is then neutralised by the choice of measurement rather than by
    reshuffling the data until it goes away.

    This is therefore the second independent argument for the same decision.
    The first came from the class confound in the audit. Both point at a
    slice-count-independent statistic, which is why the protocol fixes one
    before the calibration half is opened.
    """
    import statistics

    out: dict[str, dict] = {}
    for label in sorted({e["label"] for e in entries}):
        per_partition = {}
        for partition in ("calibration", "test"):
            counts = [e["n_slices"] for e in entries
                      if e["label"] == label and e["partition"] == partition]
            per_partition[partition] = {
                "n_volumes": len(counts),
                "total_bscans": sum(counts),
                "mean_slices": round(statistics.mean(counts), 2) if counts else 0.0,
                "median_slices": statistics.median(counts) if counts else 0,
            }
        diff = (per_partition["calibration"]["mean_slices"]
                - per_partition["test"]["mean_slices"])
        per_partition["mean_slice_difference"] = round(diff, 2)
        out[label] = per_partition

    return {
        "by_label": out,
        "note": (
            "Slice-count imbalance across partitions is reported, not corrected. "
            "It affects any statistic summed over slices; the protocol's primary "
            "H5 statistic is per-slice (peak single-B-scan IRF area), which is "
            "slice-count independent, so the imbalance does not bias it. "
            "See utils/volumetry.py::peak_slice_area."
        ),
    }


def build_manifest(root: Path, seed: int, block_size: int) -> dict:
    volumes = volume_dirs(root)
    assignment = assign_partitions(volumes, seed, block_size)

    print(f"  analysing {len(volumes)} volumes for duplicates "
          f"({len(volumes) * (len(volumes) - 1) // 2} pairs)...")
    dup = duplicate_analysis(volumes)

    counters: dict[str, int] = {}
    entries = []
    for label, v in volumes:
        key = f"{label}/{v.name}"
        counters[label] = counters.get(label, 0) + 1
        paths = slice_paths(v)
        h = hashlib.sha256()
        for p in paths:
            h.update(hashlib.sha256(p.read_bytes()).hexdigest().encode("ascii"))
            h.update(b"\n")
        entries.append({
            "anon_id": f"NOOR-{label}-{counters[label]:03d}",
            "source_folder": key,
            "label": label,
            "partition": assignment[key],
            "n_slices": len(paths),
            "volume_sha256": h.hexdigest(),
        })

    counts: dict[str, dict[str, int]] = {}
    for e in entries:
        counts.setdefault(e["partition"], {}).setdefault(e["label"], 0)
        counts[e["partition"]][e["label"]] += 1

    # Hash of the assignment alone, so a later edit to any anon_id, label or
    # partition is detectable independently of formatting changes elsewhere.
    body = "\n".join(f"{e['anon_id']}|{e['source_folder']}|{e['label']}|"
                     f"{e['partition']}|{e['volume_sha256']}"
                     for e in sorted(entries, key=lambda e: e["anon_id"]))
    manifest_sha = hashlib.sha256(body.encode("utf-8")).hexdigest()

    overlap = sorted(
        {e["source_folder"] for e in entries if e["partition"] == "calibration"} &
        {e["source_folder"] for e in entries if e["partition"] == "test"})

    balance = covariate_balance(entries)

    return {
        "frozen_utc": datetime.now(timezone.utc).isoformat(),
        "purpose": ("Frozen calibration / held-out test split for H5. Created "
                     "before any threshold calibration; see attestation."),
        "seed": seed,
        "block_size": block_size,
        "calibration_per_class": CALIBRATION_PER_CLASS,
        "script": Path(__file__).name,
        "script_sha256": script_sha256(),
        "python": sys.version.split()[0],
        "source_root": str(root),
        "n_volumes": len(entries),
        "partition_counts": counts,
        "manifest_sha256": manifest_sha,
        "postconditions": {
            "no_volume_in_both_partitions": not overlap,
            "volumes_in_both_partitions": overlap,
            "every_volume_assigned": len(assignment) == len(entries),
            "no_exact_duplicate_bscans": dup["exact_duplicate_bscans"] == 0,
            "no_near_duplicate_volumes": not dup["pairs_above_alert_threshold"],
        },
        "attestation": {
            "written_before_calibration": True,
            "held_out_labels_used_to_choose_thresholds": False,
            "statement": (
                "This manifest was created before any Noor threshold was "
                "calibrated and before any Noor decision-rule output was "
                "inspected. Thresholds are to be chosen using the calibration "
                "partition only. The test partition is to be evaluated once, "
                "after the thresholds are locked, and not used to revise them."
            ),
        },
        # Reported, not corrected. See covariate_balance() for why the split
        # is not re-rolled to even this out.
        "covariate_balance": balance,
        "patient_identity": {
            "patient_ids_available": False,
            "one_volume_per_subject_per_documentation": True,
            "documentation_source": (
                "misp.mui.ac.ir distribution page and Rasti, R., Rabbani, H., "
                "Mehridehnavi, A., & Hajizadeh, F. (2018). Macular OCT "
                "Classification Using a Multi-Scale Convolutional Neural Network "
                "Ensemble. IEEE Transactions on Medical Imaging, 37(4), 1024-1034."
            ),
            "statement": (
                "The files themselves carry no patient identifiers, so volumes "
                "cannot be grouped by patient from the data. The dataset "
                "documentation resolves the question instead: the cohort is 148 "
                "subjects across 148 volumes (50 normal, 48 AMD, 50 DME), i.e. "
                "one volume per subject and therefore no fellow-eye pairs. A "
                "volume-level split is then a patient-level split. This rests on "
                "the documentation rather than on anything verifiable in the "
                "files, so it is recorded as a sourced claim, not a measurement; "
                "the image-based checks below independently confirm that no "
                "volume duplicates or rescans another, which is what the files "
                "can establish on their own."
            ),
            "duplicate_analysis": dup,
        },
        "volumes": sorted(entries, key=lambda e: e["anon_id"]),
    }


def verify(path: Path, root: Path) -> int:
    """Re-derive the split from the recorded seed and compare to the manifest."""
    stored = json.loads(path.read_text(encoding="utf-8"))
    print(f"Verifying {path}")
    print(f"  frozen       : {stored['frozen_utc']}")
    print(f"  seed         : {stored['seed']}  block_size {stored['block_size']}")

    ok = True

    live_script = script_sha256()
    if live_script != stored["script_sha256"]:
        print(f"  [FAIL] splitting script has changed since the freeze")
        print(f"         manifest {stored['script_sha256'][:16]}  now {live_script[:16]}")
        ok = False
    else:
        print("  [PASS] splitting script unchanged since the freeze")

    entries = stored["volumes"]
    body = "\n".join(f"{e['anon_id']}|{e['source_folder']}|{e['label']}|"
                     f"{e['partition']}|{e['volume_sha256']}"
                     for e in sorted(entries, key=lambda e: e["anon_id"]))
    if hashlib.sha256(body.encode("utf-8")).hexdigest() != stored["manifest_sha256"]:
        print("  [FAIL] manifest body does not match its recorded hash -- edited")
        ok = False
    else:
        print("  [PASS] manifest body matches its recorded hash")

    volumes = volume_dirs(root)
    rederived = assign_partitions(volumes, stored["seed"], stored["block_size"])
    mismatches = [e["source_folder"] for e in entries
                  if rederived.get(e["source_folder"]) != e["partition"]]
    if mismatches:
        print(f"  [FAIL] {len(mismatches)} volumes do not match the re-derived split")
        for m in mismatches[:10]:
            print(f"         {m}")
        ok = False
    else:
        print("  [PASS] split re-derives exactly from the recorded seed")

    changed = []
    for e in entries:
        label, name = e["source_folder"].split("/", 1)
        match = [v for lab, v in volumes if lab == label and v.name == name]
        if not match:
            changed.append(f"{e['source_folder']} (missing)")
            continue
        h = hashlib.sha256()
        for p in slice_paths(match[0]):
            h.update(hashlib.sha256(p.read_bytes()).hexdigest().encode("ascii"))
            h.update(b"\n")
        if h.hexdigest() != e["volume_sha256"]:
            changed.append(f"{e['source_folder']} (pixels changed)")
    if changed:
        print(f"  [FAIL] {len(changed)} volumes differ from their recorded checksum")
        for c in changed[:10]:
            print(f"         {c}")
        ok = False
    else:
        print(f"  [PASS] all {len(entries)} volume checksums match on disk")

    print("\n  VERIFIED" if ok else "\n  VERIFICATION FAILED")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=r"C:\Users\Lenovo\Desktop\Data M2")
    ap.add_argument("--out", default=str(MANIFEST_PATH))
    ap.add_argument("--seed", type=int, default=SPLIT_SEED)
    ap.add_argument("--block-size", type=int, default=1,
                    help="Keep this many consecutively numbered volumes together "
                          "(2 = insure against adjacent fellow-eye encoding)")
    ap.add_argument("--verify", action="store_true",
                    help="Re-derive the split and compare against the manifest")
    ap.add_argument("--force", action="store_true",
                    help="Overwrite an existing manifest -- this breaks the freeze")
    args = ap.parse_args()

    root = Path(args.root)
    out = Path(args.out)

    if args.verify:
        if not out.exists():
            print(f"No manifest at {out} to verify.")
            return 1
        return verify(out, root)

    if out.exists() and not args.force:
        print(f"A frozen manifest already exists at {out}.")
        print("Refusing to overwrite it: freezing it is the point. Use --verify to")
        print("check it still holds, or --force to deliberately re-freeze (which")
        print("invalidates any calibration already performed against it).")
        return 1

    out.parent.mkdir(parents=True, exist_ok=True)
    print(f"Freezing Noor split from {root}")
    manifest = build_manifest(root, args.seed, args.block_size)

    with open(out, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print("\n" + "=" * 72)
    print("FROZEN SPLIT")
    print("=" * 72)
    for partition in ("calibration", "test"):
        counts = manifest["partition_counts"].get(partition, {})
        total = sum(counts.values())
        detail = "  ".join(f"{k}={v}" for k, v in sorted(counts.items()))
        print(f"  {partition:12s} n={total:3d}   {detail}")
    print(f"\n  seed            : {manifest['seed']}")
    print(f"  block size      : {manifest['block_size']}")
    print(f"  script sha256   : {manifest['script_sha256'][:32]}...")
    print(f"  manifest sha256 : {manifest['manifest_sha256'][:32]}...")

    print("\n  Postconditions:")
    for k, v in manifest["postconditions"].items():
        if isinstance(v, bool):
            print(f"    [{'PASS' if v else 'FAIL'}] {k}")

    dup = manifest["patient_identity"]["duplicate_analysis"]
    print(f"\n  Duplicate analysis:")
    print(f"    {dup['total_bscans']} B-scans, {dup['unique_bscan_hashes']} unique hashes, "
          f"{dup['exact_duplicate_bscans']} repeated")
    c = dup["central_slice_correlation"]
    print(f"    central-slice correlation over {dup['pairs_compared']} pairs: "
          f"median {c['median']}  p99 {c['p99']}  max {c['max']}")
    print(f"    pairs above {dup['alert_threshold']}: "
          f"{len(dup['pairs_above_alert_threshold'])}")

    failed = [k for k, v in manifest["postconditions"].items()
              if isinstance(v, bool) and not v]
    print(f"\nWrote {out}")
    if failed:
        print("\n  ONE OR MORE POSTCONDITIONS FAILED -- do not calibrate against "
              "this split.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
