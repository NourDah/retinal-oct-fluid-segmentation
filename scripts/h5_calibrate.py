"""Calibrate the H5 threshold on the calibration half, then lock it.

WHAT THIS SCRIPT IS ALLOWED TO SEE
----------------------------------
The 50 calibration volumes and their labels. Nothing else. The held-out half's
measurements are present in the input file -- they were measured blind in the
same pass -- and this script filters them out before any label is joined, then
asserts that it never looked. The held-out half is scored by a separate
script, once, after the threshold written here is locked.

Calibrating and reporting on the same volumes would choose the threshold to
fit the cases it is then judged against, which is the same error the
predeclared-loss rule prevents on the training side.

THE RULE
--------
Youden's J: the cut maximising sensitivity + specificity - 1. Approved by the
supervisor on 17 October 2026, on the grounds that no clinically justified
sensitivity target had been predeclared. The function's former default of 0.95
sensitivity is explicitly disabled -- `calibrate_thresholds` now refuses a
sensitivity target unless the rule is set to "sensitivity" AND a written
rationale is supplied -- because the protocol withdrew that target for having
been set without clinical rationale, prevalence or a confidence bound.

Youden's J is symmetric, so it cannot be accused of having been tuned toward
either error, and it needs no clinical asymmetry to be declared. It yields a
single cut rather than a rule-out/rule-in band: with no asymmetry there is no
borderline region to refer for human review.

THE STATISTIC
-------------
Peak single-B-scan intraretinal fluid area in pixels, measured on each
B-scan's native grid. Slice-count independent, which matters here because the
audit found slice count confounded with class in this cohort.

WHAT IS LOCKED
--------------
The threshold, the rule that produced it, the calibration half's identifiers,
the model checkpoint's hash, and a hash over the whole record. Once written,
the file is not overwritten without --force: a threshold that can be quietly
recalibrated after seeing the held-out result is not locked.

Usage:
    python scripts/h5_calibrate.py
"""
from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training import protocol  # noqa: E402
from training.assessment import calibrate_thresholds  # noqa: E402

POSITIVE_LABEL = "DME"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                  formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--measurements", type=Path,
                    default=Path("results/h5_noor_measurements.json"))
    ap.add_argument("--split", type=Path,
                    default=Path("audit/noor_split_manifest.json"))
    ap.add_argument("--out", type=Path,
                    default=Path("results/h5_threshold_locked.json"))
    ap.add_argument("--force", action="store_true",
                    help="Overwrite an existing locked threshold. Recorded if used.")
    args = ap.parse_args()

    if args.out.exists() and not args.force:
        raise SystemExit(
            f"{args.out} already exists. The threshold is locked; recalibrating "
            f"after the held-out half has been seen would invalidate H5. Pass "
            f"--force only if the held-out half has NOT been scored, and say "
            f"why in the protocol's amendment log."
        )

    measured = json.loads(args.measurements.read_text(encoding="utf-8"))
    split = json.loads(args.split.read_text(encoding="utf-8"))

    # Labels come from the frozen split manifest, keyed by anonymous id.
    labels = {v["anon_id"]: v["label"] for v in split["volumes"]}
    partitions = {v["anon_id"]: v["partition"] for v in split["volumes"]}

    # FILTER FIRST, JOIN SECOND. The held-out rows are dropped before any
    # label is attached, so this process never holds a (held-out measurement,
    # held-out label) pair in memory at all.
    calibration = [r for r in measured["measurements"]
                   if r["partition"] == "calibration"]
    held_out_ids = {r["anon_id"] for r in measured["measurements"]
                    if r["partition"] != "calibration"}
    assert not {r["anon_id"] for r in calibration} & held_out_ids

    for row in calibration:
        if partitions[row["anon_id"]] != "calibration":
            raise SystemExit(
                f"{row['anon_id']} is '{row['partition']}' in the measurements "
                f"and '{partitions[row['anon_id']]}' in the frozen split. "
                f"Refusing to calibrate on a disputed partition.")

    values = [float(r["peak_slice_area_px"]) for r in calibration]
    binary = [1 if labels[r["anon_id"]] == POSITIVE_LABEL else 0
              for r in calibration]

    print("=" * 76)
    print("  H5 CALIBRATION -- calibration half only, Youden's J")
    print("=" * 76)
    print(f"  measurements   {args.measurements}")
    print(f"  model          {measured['model_arm']}, "
          f"{measured['model_epochs']} epochs, checkpoint "
          f"{measured['model_checkpoint_sha256'][:16]}...")
    print(f"  statistic      peak single-B-scan IRF area, px, native grid")
    print(f"  calibration    {len(calibration)} volumes "
          f"({sum(binary)} {POSITIVE_LABEL}, {len(binary) - sum(binary)} control)")
    print(f"  held out       {len(held_out_ids)} volumes -- EXCLUDED before any "
          f"label was joined")
    print()
    positives = [v for v, y in zip(values, binary) if y == 1]
    negatives = [v for v, y in zip(values, binary) if y == 0]
    print(f"  {POSITIVE_LABEL:<8} peak area  median {statistics.median(positives):>9.0f}"
          f"   range {min(positives):>6.0f} - {max(positives):>7.0f}")
    print(f"  control  peak area  median {statistics.median(negatives):>9.0f}"
          f"   range {min(negatives):>6.0f} - {max(negatives):>7.0f}")
    print()

    thresholds, report = calibrate_thresholds(
        values, binary, units="px2", rule="youden",
        provenance=(
            f"Noor calibration half, {len(calibration)} volumes, "
            f"peak single-B-scan IRF area in px on the native grid; model "
            f"{measured['model_arm']} checkpoint "
            f"{measured['model_checkpoint_sha256'][:16]}; Youden's J, approved "
            f"by the supervisor 17 October 2026; calibrated "
            f"{datetime.now(timezone.utc).date().isoformat()}"
        ),
    )

    boundary = report["negative_boundary"]
    print(f"  rule           {report['rule']}  "
          f"(target_sensitivity = {report['target_sensitivity']}, i.e. disabled)")
    print(f"  chosen cut     {thresholds.negative_max:.0f} px²")
    print(f"  Youden's J     {report['youden_j_at_chosen_cut']}")
    print(f"  on calibration sensitivity {boundary['sensitivity']:.4f}, "
          f"specificity {boundary['specificity']:.4f}, "
          f"precision {boundary['precision']:.4f}")
    print()
    print("  These are CALIBRATION figures. They are not the H5 result: a")
    print("  threshold chosen to maximise J on these volumes will do better on")
    print("  them than on any other set. The result is the held-out half.")

    record = {
        "locked_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "purpose": "The frozen H5 decision threshold. Locked before the "
                    "held-out half was scored.",
        "rule": report["rule"],
        "rule_approved_by": "supervisor, 17 October 2026",
        "target_sensitivity": report["target_sensitivity"],
        "statistic": "peak single-B-scan IRF area in px, native grid",
        "units": thresholds.units,
        "threshold_px2": thresholds.negative_max,
        "positive_min_px2": thresholds.positive_min,
        "single_cut": thresholds.negative_max == thresholds.positive_min,
        "youden_j": report["youden_j_at_chosen_cut"],
        "calibration_performance": {
            "sensitivity": boundary["sensitivity"],
            "specificity": boundary["specificity"],
            "precision": boundary["precision"],
            "note": "On the calibration half, where the cut was chosen. Not "
                     "the H5 result and not to be reported as one.",
        },
        "calibration_set": {
            "n": len(calibration),
            "n_positive": sum(binary),
            "n_negative": len(binary) - sum(binary),
            "anon_ids": sorted(r["anon_id"] for r in calibration),
        },
        "held_out_set": {
            "n": len(held_out_ids),
            "scored": False,
            "note": "Excluded from this script before any label was joined. "
                     "To be scored exactly once, by scripts/h5_evaluate.py.",
        },
        "model": {
            "arm": measured["model_arm"],
            "epochs": measured["model_epochs"],
            "checkpoint_sha256": measured["model_checkpoint_sha256"],
            "training_groups": measured["model_training_groups"],
        },
        "protocol": protocol.as_dict(),
        "split_manifest_sha256": split["manifest_sha256"],
        "measurements_sha256": hashlib.sha256(
            args.measurements.read_bytes()).hexdigest(),
        "provenance": thresholds.provenance,
        "sweep": report["sweep"],
        "forced_overwrite": bool(args.force),
    }
    body = json.dumps({k: v for k, v in record.items() if k != "sweep"},
                      sort_keys=True)
    record["record_sha256"] = hashlib.sha256(body.encode("utf-8")).hexdigest()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(record, indent=2), encoding="utf-8")
    print()
    print(f"  LOCKED -> {args.out}")
    print(f"       record sha256 {record['record_sha256'][:32]}...")
    print()
    print("  The held-out half has not been read. Score it once with")
    print("  scripts/h5_evaluate.py; this script will refuse to recalibrate")
    print("  over a locked threshold without --force.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
