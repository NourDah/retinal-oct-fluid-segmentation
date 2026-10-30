"""Score the Noor held-out half, once. This is the H5 result.

WHAT MAKES THIS THE RESULT AND NOT A SECOND CALIBRATION
-------------------------------------------------------
The threshold is read from results/h5_threshold_locked.json and is not
recomputed, adjusted or tuned here. The script verifies that the locked record
is intact, that the measurements it scores came from the same model checkpoint
the threshold was calibrated against, and that the split manifest has not
changed since. If any of those fails it refuses rather than scoring against a
threshold whose provenance is in doubt.

It then writes its own record and, by default, refuses to run a second time.
The protocol allows the held-out half to be read exactly once; a script that
can be re-run freely until the numbers look better is not a single evaluation,
whatever the protocol says. Re-running requires --force, which is recorded in
the output, so a second look cannot be silent.

WHAT IS REPORTED
----------------
Sensitivity, specificity, precision, accuracy and Youden's J on the held-out
half, each with a 95% interval, because a proportion from 25 cases and 25
controls carries real uncertainty and a point estimate alone would overstate
what this cohort can establish. The confusion matrix is given in full.

Two interval methods are used, and which one applies to which quantity is
not arbitrary. The four proportions get exact Clopper-Pearson intervals.
Youden's J is not a single binomial proportion -- it combines two of them,
estimated on different volumes -- so it keeps a stratified percentile
bootstrap that resamples cases and controls within their own class.

An earlier version of this script used the bootstrap for all five. At this
sample size that is anti-conservative: a resampled proportion can only land
on a multiple of 1/25, and the percentile rule then reports an interval
narrower than the data support. It gave [0.88, 1.00] for a specificity whose
exact interval is [0.796, 0.999]. The point estimates were unaffected.

HOW THE RESULT MUST BE READ
---------------------------
The protocol fixes this in advance, and it is repeated here because it is the
part most easily lost in a summary. H5 is not segmentation validation: the
Noor cohort carries one diagnosis per volume and no pixel masks, so no Dice,
no boundary error and no segmentation accuracy of any kind is computed on it.
What is evaluated is narrower -- whether a decision rule applied to predicted
intraretinal fluid separates the selected oedema volumes from the selected
control volumes in this cohort.

The measurement is in pixel units on each B-scan's native grid, because the
cohort's physical voxel spacing could not be recovered. Volumes are therefore
comparable only between scans of equal dimensions, and the cohort is not
uniform in field of view or acquisition settings. The protocol declared the
consequence in advance: the result is reported as exploratory, with the
sensitivity and specificity presented as attenuated by measurement noise of
unknown size rather than as clean estimates.

Usage:
    python scripts/h5_evaluate.py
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

import numpy as np  # noqa: E402

from training import protocol  # noqa: E402

POSITIVE_LABEL = "DME"
RESAMPLES = 10_000
BOOTSTRAP_SEED = 20261017


def metrics_from(calls: list[int], truth: list[int]) -> dict:
    tp = sum(1 for c, t in zip(calls, truth) if c == 1 and t == 1)
    fp = sum(1 for c, t in zip(calls, truth) if c == 1 and t == 0)
    fn = sum(1 for c, t in zip(calls, truth) if c == 0 and t == 1)
    tn = sum(1 for c, t in zip(calls, truth) if c == 0 and t == 0)
    sensitivity = tp / (tp + fn) if (tp + fn) else float("nan")
    specificity = tn / (tn + fp) if (tn + fp) else float("nan")
    precision = tp / (tp + fp) if (tp + fp) else float("nan")
    return {
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "sensitivity": sensitivity, "specificity": specificity,
        "precision": precision,
        "accuracy": (tp + tn) / len(calls) if calls else float("nan"),
        "youden_j": sensitivity + specificity - 1,
    }


def clopper_pearson(successes: int, trials: int, alpha: float = 0.05) -> dict:
    """The exact binomial interval for a proportion.

    Exact rather than bootstrapped because the bootstrap cannot represent
    uncertainty finer than 1/n, and with n = 25 that is coarse enough to
    report an interval narrower than the evidence warrants.
    """
    from scipy.stats import beta
    lower = (0.0 if successes == 0
             else float(beta.ppf(alpha / 2, successes, trials - successes + 1)))
    upper = (1.0 if successes == trials
             else float(beta.ppf(1 - alpha / 2, successes + 1,
                                 trials - successes)))
    return {"ci_lower": round(lower, 4), "ci_upper": round(upper, 4),
            "method": "Clopper-Pearson exact binomial",
            "successes": successes, "trials": trials}


def proportion_intervals(confusion: dict) -> dict:
    """Each reported proportion, with the counts it is a proportion of."""
    tp, fp = confusion["tp"], confusion["fp"]
    tn, fn = confusion["tn"], confusion["fn"]
    return {
        "sensitivity": clopper_pearson(tp, tp + fn),
        "specificity": clopper_pearson(tn, tn + fp),
        "precision": clopper_pearson(tp, tp + fp),
        "accuracy": clopper_pearson(tp + tn, tp + tn + fp + fn),
    }


def bootstrap(calls: list[int], truth: list[int], key: str) -> dict:
    """Percentile interval over volumes, resampled as (call, label) pairs.

    The resampling unit is the volume, as it is for every other interval in
    this study. Cases and controls are resampled within their own class so
    that every resample retains both -- a resample of 50 volumes drawn freely
    can contain no controls at all, which makes specificity undefined and
    silently biases the interval that survives.
    """
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    positive = [i for i, t in enumerate(truth) if t == 1]
    negative = [i for i, t in enumerate(truth) if t == 0]
    values = []
    for _ in range(RESAMPLES):
        picks = (list(rng.choice(positive, len(positive), replace=True))
                 + list(rng.choice(negative, len(negative), replace=True)))
        sample = metrics_from([calls[i] for i in picks], [truth[i] for i in picks])
        value = sample[key]
        if value == value:                      # skip a NaN rather than count it
            values.append(value)
    lo, hi = np.percentile(values, [2.5, 97.5])
    return {"ci_lower": round(float(lo), 4), "ci_upper": round(float(hi), 4),
            "resamples": len(values)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                  formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--measurements", type=Path,
                    default=Path("results/h5_noor_measurements.json"))
    ap.add_argument("--threshold", type=Path,
                    default=Path("results/h5_threshold_locked.json"))
    ap.add_argument("--split", type=Path,
                    default=Path("audit/noor_split_manifest.json"))
    ap.add_argument("--out", type=Path, default=Path("results/h5_heldout_result.json"))
    ap.add_argument("--force", action="store_true",
                    help="Score the held-out half again. Recorded in the output.")
    args = ap.parse_args()

    if args.out.exists() and not args.force:
        raise SystemExit(
            f"{args.out} already exists. The protocol allows the held-out half "
            f"to be read exactly once, and it has been read. Re-running needs "
            f"--force, which is recorded in the output, and any second look "
            f"must be disclosed in the thesis."
        )

    locked = json.loads(args.threshold.read_text(encoding="utf-8"))
    measured = json.loads(args.measurements.read_text(encoding="utf-8"))
    split = json.loads(args.split.read_text(encoding="utf-8"))

    # --- provenance checks, before anything is scored --------------------
    body = json.dumps({k: v for k, v in locked.items()
                        if k not in ("sweep", "record_sha256")}, sort_keys=True)
    if hashlib.sha256(body.encode("utf-8")).hexdigest() != locked["record_sha256"]:
        raise SystemExit(
            "The locked threshold record does not match its own hash. It has "
            "been edited since it was locked; refusing to score against it.")
    if measured["model_checkpoint_sha256"] != locked["model"]["checkpoint_sha256"]:
        raise SystemExit(
            "These measurements come from a different model checkpoint than the "
            "threshold was calibrated against. Refusing: the threshold is only "
            "valid for the model that produced the measurements it was fitted to.")
    if split["manifest_sha256"] != locked["split_manifest_sha256"]:
        raise SystemExit(
            "The split manifest has changed since the threshold was locked. "
            "Refusing: the held-out half may no longer be the same volumes.")
    if hashlib.sha256(args.measurements.read_bytes()).hexdigest() != \
            locked["measurements_sha256"]:
        raise SystemExit(
            "The measurements file has changed since calibration. Refusing.")

    labels = {v["anon_id"]: v["label"] for v in split["volumes"]}
    held_out = [r for r in measured["measurements"] if r["partition"] == "test"]
    if len(held_out) != locked["held_out_set"]["n"]:
        raise SystemExit(
            f"{len(held_out)} held-out volumes against "
            f"{locked['held_out_set']['n']} recorded at calibration.")
    if set(r["anon_id"] for r in held_out) & set(locked["calibration_set"]["anon_ids"]):
        raise SystemExit("A calibration volume appears in the held-out half.")

    cut = float(locked["threshold_px2"])
    truth = [1 if labels[r["anon_id"]] == POSITIVE_LABEL else 0 for r in held_out]
    # Called positive when the measurement EXCEEDS the cut, the same
    # convention the calibration sweep used.
    calls = [1 if float(r["peak_slice_area_px"]) > cut else 0 for r in held_out]

    result = metrics_from(calls, truth)
    # Exact intervals for the proportions; the bootstrap only for J,
    # which is not a proportion.
    intervals = proportion_intervals(confusion)
    intervals["youden_j"] = bootstrap(calls, truth, "youden_j")

    print("=" * 76)
    print("  H5 HELD-OUT EVALUATION -- read once")
    print("=" * 76)
    print(f"  threshold   {cut:.0f} px²  ({locked['rule']}, locked "
          f"{locked['locked_utc'][:10]})")
    print(f"  model       {locked['model']['arm']}, "
          f"{locked['model']['epochs']} epochs")
    print(f"  held out    {len(held_out)} volumes "
          f"({sum(truth)} {POSITIVE_LABEL}, {len(truth) - sum(truth)} control)")
    print(f"  provenance  threshold record, checkpoint, split manifest and "
          f"measurements all verified")
    print()
    print(f"              {'predicted +':>14}{'predicted -':>14}")
    print(f"  actual +    {result['tp']:>14}{result['fn']:>14}")
    print(f"  actual -    {result['fp']:>14}{result['tn']:>14}")
    print()
    for key, label in (("sensitivity", "Sensitivity"), ("specificity", "Specificity"),
                        ("precision", "Precision"), ("accuracy", "Accuracy"),
                        ("youden_j", "Youden's J")):
        ci = intervals[key]
        print(f"  {label:<13}{result[key]:>7.4f}   95% CI "
              f"[{ci['ci_lower']:.4f}, {ci['ci_upper']:.4f}]")
    print()
    positives = [float(r["peak_slice_area_px"]) for r, t in zip(held_out, truth) if t == 1]
    negatives = [float(r["peak_slice_area_px"]) for r, t in zip(held_out, truth) if t == 0]
    print(f"  {POSITIVE_LABEL:<8} peak area  median {statistics.median(positives):>9.0f}"
          f"   range {min(positives):>6.0f} - {max(positives):>7.0f}")
    print(f"  control  peak area  median {statistics.median(negatives):>9.0f}"
          f"   range {min(negatives):>6.0f} - {max(negatives):>7.0f}")
    print()
    print("  Exploratory. Pixel units on each B-scan's native grid, because the")
    print("  cohort's physical voxel spacing could not be recovered, and the")
    print("  cohort is not uniform in field of view. The estimates are")
    print("  attenuated by measurement noise of unknown size. This is not")
    print("  segmentation validation: no Dice is computable on this cohort.")

    record = {
        "evaluated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "purpose": "The H5 result: the locked threshold applied once to the "
                    "Noor held-out half.",
        "threshold_px2": cut,
        "rule": locked["rule"],
        "threshold_locked_utc": locked["locked_utc"],
        "threshold_record_sha256": locked["record_sha256"],
        "statistic": locked["statistic"],
        "units": locked["units"],
        "model": locked["model"],
        "protocol": protocol.as_dict(),
        "n_volumes": len(held_out),
        "n_positive": sum(truth),
        "n_negative": len(truth) - sum(truth),
        "confusion": {k: result[k] for k in ("tp", "fp", "fn", "tn")},
        "metrics": {k: round(result[k], 4) for k in
                     ("sensitivity", "specificity", "precision", "accuracy",
                      "youden_j")},
        "confidence_intervals": intervals,
        "interval_method": {
            "proportions": "Clopper-Pearson exact binomial, 95%",
            "youden_j": "stratified percentile bootstrap over volumes, cases and controls resampled within class",
            "changed": "Proportions moved from the stratified bootstrap to exact binomial intervals; the bootstrap is anti-conservative when the statistic can only take values on a 1/25 lattice. Point estimates unchanged.",
        },
        "bootstrap": {"resamples": RESAMPLES, "seed": BOOTSTRAP_SEED,
                       "unit": "volume, resampled within class so every "
                                "resample retains both classes"},
        "calibration_performance_for_comparison": locked["calibration_performance"],
        "per_volume": [
            {"anon_id": r["anon_id"],
             "peak_slice_area_px": r["peak_slice_area_px"],
             "n_slices": r["n_slices"],
             "called": "positive" if c else "negative",
             "label": labels[r["anon_id"]],
             "correct": bool(c == t)}
            for r, c, t in zip(held_out, calls, truth)],
        "reporting_constraints": [
            "Exploratory: pixel units, physical spacing unrecoverable.",
            "Acquisition heterogeneity attenuates the estimates by an unknown "
            "amount; they are not clean estimates.",
            "Not segmentation validation: this cohort has no pixel masks, so "
            "no Dice or boundary error is computable on it.",
            "The finding is a thresholded measurement of segmented fluid, "
            "reported as fluid present and consistent with oedema, never as a "
            "diagnosis.",
        ],
        "forced_rerun": bool(args.force),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(record, indent=2), encoding="utf-8")
    print()
    print(f"  Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
