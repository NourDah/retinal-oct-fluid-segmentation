"""Exploratory calibration-set sensitivity analysis for H5.

What a sensitivity-weighted operating point would give ON THE CALIBRATION
HALF ONLY. This is not an H5 result and cannot be read as one. The locked
Youden threshold is the sole confirmatory rule, by the supervisor's direction
of 17 October 2026, and no alternative threshold is to be evaluated on the
held-out cohort.

WHY THIS EXISTS
---------------
The H5 result is a Youden-selected threshold scored once on the held-out half:
sensitivity 0.44, specificity 0.96, Youden J 0.40. The obvious question is
whether a threshold favouring sensitivity would do better, and the honest
answer is that this split cannot say. The held-out half has had the single
look the protocol allows. Re-selecting a threshold and re-scoring it there
would choose an operating point against the data it is judged on, which is
the exact error the split exists to prevent and the error this thesis
criticises elsewhere in H4.

So this script answers the narrower question that CAN be answered without
spending data: on the calibration half, where the threshold was always
permitted to be fitted, what does the sensitivity-specificity trade-off look
like at targets higher than Youden's?

WHAT THIS IS NOT
----------------
Every figure here is CALIBRATION performance: the operating point is chosen
on the same fifty volumes whose performance at it is then reported. Such
figures are optimistic by construction, and the size of that optimism is
exactly what the held-out half was reserved to measure -- the locked Youden
point scored 0.68 on this half and 0.40 on the other. These numbers are
therefore comparable with that 0.68 and with nothing else. In particular
they are NOT comparable with the held-out 0.40, they are NOT an improvement
on it, and no held-out score at any of these thresholds exists or will be
computed.

The confidence intervals below resample the calibration volumes at a fixed
cut. They describe sampling uncertainty at that cut. They do NOT correct for
the cut having been chosen on the same data, so the true uncertainty is
wider than they show.

ONE STRUCTURAL CAVEAT, WHICH MATTERS MORE THAN THE NUMBERS
----------------------------------------------------------
The two halves are not equivalent in disease severity. Median peak IRF area
among the oedema volumes is 2,732 px on the calibration half against 1,858 px
on the held-out half, a difference already recorded in the H5 audit. The
calibration half is the more severe one. A cut fitted here is therefore
expected to sit high relative to a representative cohort, and its sensitivity
on milder eyes would be lower than the figures below suggest. That is
reasoning from the severity figures already reported, not a further look at
the held-out half.

AUTHORITY
---------
Added 17 October 2026 at the author's instruction, as a declared post-hoc
exploration of the calibration half. It changes no hypothesis, no threshold,
no splitting rule and no model-selection procedure: the locked threshold
record is read but never rewritten, and this script refuses to touch it.
Pending the supervisor's confirmation that a labelled calibration-only figure
is admissible in the thesis.

Usage:
    python scripts/h5_calibration_operating_points.py
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

from training import protocol  # noqa: E402
from training.assessment import calibrate_thresholds  # noqa: E402

POSITIVE_LABEL = "DME"
RESAMPLES = 10_000
BOOTSTRAP_SEED = 20261017

# Each target needs a stated reason: calibrate_thresholds refuses a bare
# number, because a target without a rationale is what the protocol withdrew.
TARGETS = [
    (0.80, "A screening rule missing one oedema eye in five is the weakest "
           "operating point worth tabulating; included as the lower anchor of "
           "the trade-off rather than as a candidate."),
    (0.90, "The conventional screening target in this literature, and the "
           "one most often tabulated where a fluid measurement is carried "
           "through to a decision. No figure from any other study is "
           "reproduced or compared here."),
    (0.95, "The target the protocol originally carried and withdrew on 13 "
           "October 2026 for having been set without clinical rationale, "
           "prevalence or a confidence bound. Tabulated here to show what it "
           "would have cost, not to reinstate it."),
]


def metrics_at(cut: float, values: list[float], truth: list[int]) -> dict:
    """Performance at a fixed cut. Positive when the measurement exceeds it."""
    calls = [1 if v > cut else 0 for v in values]
    tp = sum(1 for c, t in zip(calls, truth) if c == 1 and t == 1)
    fp = sum(1 for c, t in zip(calls, truth) if c == 1 and t == 0)
    fn = sum(1 for c, t in zip(calls, truth) if c == 0 and t == 1)
    tn = sum(1 for c, t in zip(calls, truth) if c == 0 and t == 0)
    sensitivity = tp / (tp + fn) if (tp + fn) else float("nan")
    specificity = tn / (tn + fp) if (tn + fp) else float("nan")
    return {
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "sensitivity": sensitivity, "specificity": specificity,
        "precision": tp / (tp + fp) if (tp + fp) else float("nan"),
        "youden_j": sensitivity + specificity - 1,
    }


def bootstrap_at(cut: float, values: list[float], truth: list[int],
                 key: str) -> dict:
    """Percentile interval at a FIXED cut, resampled within class.

    Fixed cut, deliberately: this is the uncertainty of the performance
    estimate, not of the threshold choice. Resampling the choice as well
    would need a nested procedure, and the honest summary is that the
    interval below is narrower than the truth.
    """
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    positive = [i for i, t in enumerate(truth) if t == 1]
    negative = [i for i, t in enumerate(truth) if t == 0]
    drawn = []
    for _ in range(RESAMPLES):
        picks = (list(rng.choice(positive, len(positive), replace=True))
                 + list(rng.choice(negative, len(negative), replace=True)))
        sample = metrics_at(cut, [values[i] for i in picks],
                            [truth[i] for i in picks])
        if sample[key] == sample[key]:
            drawn.append(sample[key])
    lo, hi = np.percentile(drawn, [2.5, 97.5])
    return {"ci_lower": round(float(lo), 4), "ci_upper": round(float(hi), 4)}


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--measurements", type=Path,
                    default=Path("results/h5_noor_measurements.json"))
    ap.add_argument("--split", type=Path,
                    default=Path("audit/noor_split_manifest.json"))
    ap.add_argument("--locked", type=Path,
                    default=Path("results/h5_threshold_locked.json"))
    ap.add_argument("--out", type=Path,
                    default=Path("results/h5_calibration_operating_points.json"))
    args = ap.parse_args()

    measured = json.loads(args.measurements.read_text(encoding="utf-8"))
    split = json.loads(args.split.read_text(encoding="utf-8"))
    locked = json.loads(args.locked.read_text(encoding="utf-8"))

    labels = {v["anon_id"]: v["label"] for v in split["volumes"]}

    # FILTER FIRST, JOIN SECOND -- the same discipline as h5_calibrate.py.
    # The held-out rows are dropped before any label is attached, so this
    # process never holds a (held-out measurement, held-out label) pair.
    calibration = [r for r in measured["measurements"]
                   if r["partition"] == "calibration"]
    held_out_ids = {r["anon_id"] for r in measured["measurements"]
                    if r["partition"] != "calibration"}
    assert not {r["anon_id"] for r in calibration} & held_out_ids
    if len(calibration) != locked["calibration_set"]["n"]:
        raise SystemExit(
            f"{len(calibration)} calibration volumes against "
            f"{locked['calibration_set']['n']} recorded when the threshold "
            f"was locked. Refusing: the partition has changed.")

    values = [float(r["peak_slice_area_px"]) for r in calibration]
    truth = [1 if labels[r["anon_id"]] == POSITIVE_LABEL else 0
             for r in calibration]

    print("=" * 78)
    print("  EXPLORATORY CALIBRATION-SET SENSITIVITY ANALYSIS")
    print("=" * 78)
    print("  These are CALIBRATION figures. They are not the H5 result and are")
    print("  NOT comparable with the held-out sensitivity of 0.44. The held-out")
    print("  half is not read by this script and is not scored at any of these")
    print("  thresholds.")
    print()
    print(f"  calibration    {len(calibration)} volumes "
          f"({sum(truth)} {POSITIVE_LABEL}, {len(truth) - sum(truth)} control)")
    print(f"  held out       {len(held_out_ids)} volumes -- EXCLUDED before any "
          f"label was joined")
    print(f"  statistic      peak single-B-scan IRF area, px, native grid")
    print()

    locked_cut = float(locked["threshold_px2"])
    rows = []

    # The locked Youden point, recomputed here as the reference row so the
    # comparison is like with like: same cohort, same statistic, same code.
    youden = metrics_at(locked_cut, values, truth)
    rows.append({
        "label": "Youden's J (the locked H5 rule)",
        "rule": "youden", "target_sensitivity": None,
        "rule_out_cut_px2": locked_cut, "rule_in_cut_px2": locked_cut,
        "borderline_band_px2": 0.0,
        "metrics": {k: round(youden[k], 4) for k in
                    ("sensitivity", "specificity", "precision", "youden_j")},
        "confusion": {k: youden[k] for k in ("tp", "fp", "fn", "tn")},
        "sensitivity_ci": bootstrap_at(locked_cut, values, truth, "sensitivity"),
        "specificity_ci": bootstrap_at(locked_cut, values, truth, "specificity"),
        "rationale": "The frozen rule, approved 17 October 2026. Shown as the "
                     "reference row; its held-out score is the H5 result.",
    })

    for target, rationale in TARGETS:
        try:
            thresholds, report = calibrate_thresholds(
                values, truth, units="px2", rule="sensitivity",
                target_sensitivity=target, sensitivity_rationale=rationale,
                provenance=(
                    f"Noor calibration half, {len(calibration)} volumes; "
                    f"declared post-hoc exploration of the calibration half, "
                    f"17 October 2026; NOT an H5 result"),
            )
        except ValueError as exc:
            rows.append({"label": f"Target sensitivity {target:.2f}",
                         "rule": "sensitivity", "target_sensitivity": target,
                         "unreachable": str(exc), "rationale": rationale})
            print(f"  target {target:.2f}  UNREACHABLE: {exc}")
            continue

        cut = thresholds.negative_max
        achieved = metrics_at(cut, values, truth)
        rows.append({
            "label": f"Target sensitivity {target:.2f}",
            "rule": "sensitivity", "target_sensitivity": target,
            "rule_out_cut_px2": thresholds.negative_max,
            "rule_in_cut_px2": thresholds.positive_min,
            "borderline_band_px2": round(
                thresholds.positive_min - thresholds.negative_max, 1),
            "metrics": {k: round(achieved[k], 4) for k in
                        ("sensitivity", "specificity", "precision", "youden_j")},
            "confusion": {k: achieved[k] for k in ("tp", "fp", "fn", "tn")},
            "sensitivity_ci": bootstrap_at(cut, values, truth, "sensitivity"),
            "specificity_ci": bootstrap_at(cut, values, truth, "specificity"),
            "rationale": rationale,
            "boundary_report": report["negative_boundary"],
        })

    header = (f"  {'operating point':<34}{'cut px2':>9}{'sens':>7}{'spec':>7}"
              f"{'prec':>7}{'J':>7}   {'sens 95% CI':>16}")
    print(header)
    print(f"  {'-' * 88}")
    for row in rows:
        if "unreachable" in row:
            print(f"  {row['label']:<34}{'--':>9}   not reachable on this half")
            continue
        m, ci = row["metrics"], row["sensitivity_ci"]
        print(f"  {row['label']:<34}{row['rule_out_cut_px2']:>9.0f}"
              f"{m['sensitivity']:>7.2f}{m['specificity']:>7.2f}"
              f"{m['precision']:>7.2f}{m['youden_j']:>7.2f}"
              f"   [{ci['ci_lower']:.2f}, {ci['ci_upper']:.2f}]")
    print()

    positives = [v for v, t in zip(values, truth) if t == 1]
    negatives = [v for v, t in zip(values, truth) if t == 0]
    print(f"  {POSITIVE_LABEL:<8} peak area  median "
          f"{statistics.median(positives):>9.0f}   range "
          f"{min(positives):>6.0f} - {max(positives):>7.0f}")
    print(f"  control  peak area  median {statistics.median(negatives):>9.0f}"
          f"   range {min(negatives):>6.0f} - {max(negatives):>7.0f}")
    print()
    print("  How to read this table, and how not to:")
    print("    - Every row is performance on the volumes the cut was chosen")
    print("      on, so every row is optimistic. The locked rule's row scores")
    print("      0.68 here and 0.40 on the held-out half; that gap is the")
    print("      scale of the optimism, measured.")
    print("    - The intervals hold the cut fixed, so they understate the")
    print("      uncertainty: they do not resample the choice of cut.")
    print("    - The calibration half is the more severe half (oedema median")
    print("      2,732 px against 1,858 px held out), so a cut fitted here")
    print("      sits high for a representative cohort and would be less")
    print("      sensitive on milder eyes than these rows suggest.")
    print("    - No held-out score exists for any row but the first.")

    record = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "purpose": "Exploratory calibration-set sensitivity analysis: what a "
                    "sensitivity-weighted operating point would give on the "
                    "CALIBRATION HALF only. Not an H5 result. The locked "
                    "Youden threshold is the sole confirmatory H5 rule.",
        "authority": "Supervisor's direction, 17 October 2026: the table may "
                      "be reported if labelled clearly as an exploratory "
                      "calibration-set sensitivity analysis, with the locked "
                      "Youden threshold remaining the only confirmatory H5 "
                      "rule and no alternative threshold evaluated on the "
                      "held-out cohort.",
        "not_a_result": [
            "Every figure is calibration performance: the operating point is "
            "chosen on the same 50 volumes whose performance at it is "
            "reported, so every figure is optimistic by construction.",
            "These figures are comparable with the locked rule's calibration "
            "J of 0.68 and with nothing else. They are NOT comparable with "
            "the held-out J of 0.40 and are NOT an improvement on it.",
            "No held-out score exists or will be computed at any threshold "
            "other than the locked one. The held-out half has had the single "
            "look the protocol allows.",
            "The confidence intervals hold the cut fixed and therefore do not "
            "correct for the cut having been chosen on the same data; the "
            "true uncertainty is wider.",
            "The calibration half is the more severe half (oedema median peak "
            "area 2,732 px against 1,858 px on the held-out half), so a cut "
            "fitted on it sits high relative to a representative cohort.",
        ],
        "statistic": "peak single-B-scan IRF area in px, native grid",
        "units": "px2",
        "protocol": protocol.as_dict(),
        "locked_threshold_px2": locked_cut,
        "locked_threshold_record_sha256": locked["record_sha256"],
        "held_out_untouched": True,
        "held_out_n_excluded": len(held_out_ids),
        "calibration_set": {
            "n": len(calibration), "n_positive": sum(truth),
            "n_negative": len(truth) - sum(truth),
        },
        "bootstrap": {"resamples": RESAMPLES, "seed": BOOTSTRAP_SEED,
                       "unit": "volume, resampled within class, cut held fixed"},
        "operating_points": rows,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(record, indent=2), encoding="utf-8")
    print()
    print(f"  Wrote {args.out}")
    print("  The locked threshold record was read and NOT modified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
