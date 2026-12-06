"""How much of H4's optimism is leakage, and how much is aggregation?

The H4 design varies two things at once. It varies patient independence,
which is the intended variable: the leaky set holds slices from patients
the model fitted, the clean set is a patient it never saw. But it also
varies how many patients the score pools over -- seventeen slices from
eight patients against eleven slices from one -- and that was a
consequence of the design rather than a choice.

It matters because the primary endpoint is a pooled volumetric Dice, which
weights a slice by its lesion area. Pooling across eight patients lets the
heaviest-burden slices of whichever patient has them dominate the ratio,
and with eight patients there is almost always such a patient. Pooling
within one patient has no such selection. So the leaky side is favoured by
the aggregation, before any leakage is considered.

This re-scores the same ten runs under the three aggregations the run
already recorded, which isolates the size of that effect without fitting
anything. Nothing here changes the frozen primary endpoint: the pooled
volumetric figure stays the reported H4 result. What this adds is the
sensitivity of that result to the aggregation, which the design did not
control and which the thesis therefore has to state.

Each difference carries a percentile bootstrap interval and a
leave-one-fold-out pass. The interval resamples the ten fold-level
differences as whole units, which is how the H4 interval is computed, and
it inherits the same defect: the outer folds reuse substantially overlapping
development cohorts, eight patients for gradient training and one separate
patient for inner validation in each fit, so the units are not independent
and the interval is
anti-conservative. It is reported as a descriptive spread, and an interval
excluding zero here is not confirmatory evidence. The leave-one-fold-out
pass is the more honest answer to the question the interval is usually
asked for -- whether a sign rests on one or two folds -- because dropping
a fold needs no independence assumption at all.

    python scripts/leakage_aggregation_sensitivity.py
"""
from __future__ import annotations

import argparse
import json
import statistics as st
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.analysis_leakage import (  # noqa: E402
    BOOTSTRAP_SEED, RESAMPLES, percentile_ci,
)

AGGREGATIONS = [
    ("pooled_volumetric", "leaky_dice", "clean_dice", "optimism_absolute",
     "The frozen primary endpoint: one ratio over all slices in the set, "
     "so a slice counts in proportion to its lesion area."),
    ("slice_mean", "leaky_dice_slice_mean", "clean_dice_slice_mean", None,
     "Every slice weighted equally, which removes the lesion-area "
     "weighting that the pooled statistic applies."),
    ("batch_mean", "leaky_dice_batch_mean", "clean_dice_batch_mean", None,
     "The superseded statistic: the mean of per-batch scores, which "
     "varies with the evaluation batch size. Kept here because it shows "
     "the same conclusion moving with the aggregation."),
]


def jackknife(gaps: list[float], names: list[str]) -> dict:
    """Leave one fold out at a time, and see what the sign rests on.

    A reader of the figure wants to know whether a sign is stable or the
    product of two or three folds. The percentile interval answers that
    only indirectly, and on an independence assumption that does not hold
    here. Dropping each fold in turn answers it directly and assumes
    nothing: if no single deletion changes the sign, the sign does not
    rest on one fold, whatever the interval says.
    """
    full = st.mean(gaps)
    loo = {name: round(st.mean(gaps[:i] + gaps[i + 1:]), 4)
           for i, name in enumerate(names)}
    flips = [n for n, m in loo.items() if (m > 0) != (full > 0)]
    swing = max(loo, key=lambda n: abs(loo[n] - full))
    return {
        "leave_one_out_mean": loo,
        "min": min(loo.values()),
        "max": max(loo.values()),
        "sign_survives_every_single_deletion": not flips,
        "single_folds_that_flip_the_sign": flips,
        "most_influential_fold": swing,
        "mean_without_it": loo[swing],
        "shift_without_it": round(loo[swing] - full, 4),
        "share_of_the_difference_it_carries": (
            round(1 - loo[swing] / full, 4) if full else None),
    }


def summarise(runs: list[dict], leaky_key: str, clean_key: str,
              gap_key: str | None, resamples: int, seed: int) -> dict:
    """Summarise one aggregation over the ten runs.

    `gap_key` names a difference the run recorded itself. The pooled row
    uses it so that this script and `analysis_leakage.py` bootstrap the
    identical ten numbers: the stored Dice values are rounded to four
    decimals, so subtracting them rounds twice and shifts the interval by
    a digit. Where it is None the stored values are full precision and
    their difference is exact.
    """
    leaky = [r[leaky_key] for r in runs]
    clean = [r[clean_key] for r in runs]
    gaps = ([r[gap_key] for r in runs] if gap_key
            else [a - b for a, b in zip(leaky, clean)])
    names = [r["held_out_volume"] for r in runs]
    ci = percentile_ci(gaps, np.mean, resamples, seed)
    return {
        "mean_leaky": round(st.mean(leaky), 4),
        "mean_clean": round(st.mean(clean), 4),
        "mean_optimism": round(st.mean(gaps), 4),
        "median_optimism": round(st.median(gaps), 4),
        "n_positive": sum(g > 0 for g in gaps),
        "n_runs": len(gaps),
        "mean_optimism_ci": {
            "ci_lower": round(ci["ci_lower"], 4),
            "ci_upper": round(ci["ci_upper"], 4),
            "ci_level": ci["ci_level"],
            "resamples": ci["resamples"],
            "n_units": ci["n_units"],
            "excludes_zero": ci["excludes_zero"],
            "units_are_dependent": True,
            "reading": "The ten fold-level differences are resampled as "
                       "whole units. The outer folds reuse substantially "
                       "overlapping development cohorts: each fit uses "
                       "eight patients for gradient training and one "
                       "separate patient for inner validation. The units "
                       "are therefore not independent and the interval "
                       "is anti-conservative. "
                       "Read it as a descriptive spread; excluding zero is "
                       "not confirmatory evidence.",
        },
        "jackknife": jackknife(gaps, names),
        "per_run": {name: round(g, 4) for name, g in zip(names, gaps)},
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--result", type=Path,
                    default=Path("results/leakage_2D.json"))
    ap.add_argument("--out", type=Path,
                    default=Path("results/leakage_aggregation_sensitivity.json"))
    ap.add_argument("--resamples", type=int, default=RESAMPLES)
    args = ap.parse_args()

    runs = json.loads(args.result.read_text(encoding="utf-8"))["runs"]

    record = {
        "purpose": "Sensitivity of the H4 optimism to the aggregation, on "
                   "the ten runs as already fitted and scored. No model was "
                   "refitted and the primary endpoint is unchanged.",
        "source": str(args.result),
        "n_runs": len(runs),
        "bootstrap_seed": BOOTSTRAP_SEED,
        "leaky_set": "17 slices from 8 training patients, withheld from "
                     "gradient descent",
        "clean_set": "11 slices from 1 patient, never trained on",
        "aggregations": {},
    }
    for name, leaky_key, clean_key, gap_key, why in AGGREGATIONS:
        record["aggregations"][name] = {
            "what_it_is": why,
            "difference_from": gap_key or f"{leaky_key} - {clean_key}",
            **summarise(runs, leaky_key, clean_key, gap_key, args.resamples,
                        BOOTSTRAP_SEED),
        }

    pooled = record["aggregations"]["pooled_volumetric"]
    slicew = record["aggregations"]["slice_mean"]
    lift_leaky = pooled["mean_leaky"] - slicew["mean_leaky"]
    lift_clean = pooled["mean_clean"] - slicew["mean_clean"]
    record["decomposition"] = {
        "pooling_lifts_leaky_side_by": round(lift_leaky, 4),
        "pooling_lifts_clean_side_by": round(lift_clean, 4),
        "asymmetry": round(lift_leaky - lift_clean, 4),
        "reported_optimism": pooled["mean_optimism"],
        "reading": "The difference between the two lifts is algebraic: the "
                   "two sides differ in patient count, slice count and "
                   "lesion burden as well as in aggregation rule, so it "
                   "cannot be read as the effect of the aggregation rule "
                   "on its own. What it does show is that the reported "
                   "figure is the same size as a quantity that moves with "
                   "the aggregation, so it cannot be attributed to patient "
                   "non-independence alone; and under equal slice "
                   "weighting the contrast reverses.",
    }

    args.out.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")

    print(f"{'aggregation':20} {'leaky':>7} {'clean':>7} {'difference':>11} "
          f"{'95% (dependent)':>22} {'pos':>5}")
    for name in record["aggregations"]:
        a = record["aggregations"][name]
        c = a["mean_optimism_ci"]
        span = f"[{c['ci_lower']:+.4f}, {c['ci_upper']:+.4f}]"
        print(f"{name:20} {a['mean_leaky']:7.4f} {a['mean_clean']:7.4f} "
              f"{a['mean_optimism']:+11.4f} {span:>22} "
              f"{a['n_positive']:>3}/10")
    print()
    print("leave one fold out -- no independence assumed:")
    for name in record["aggregations"]:
        j = record["aggregations"][name]["jackknife"]
        verdict = ("sign survives every single deletion"
                   if j["sign_survives_every_single_deletion"]
                   else "sign flips without "
                        + ", ".join(j["single_folds_that_flip_the_sign"]))
        print(f"  {name:20} [{j['min']:+.4f}, {j['max']:+.4f}]  {verdict}")
        print(f"  {'':20} most influential: {j['most_influential_fold']}, "
              f"without it {j['mean_without_it']:+.4f} "
              f"({j['shift_without_it']:+.4f})")
    d = record["decomposition"]
    print(f"\npooling lifts the leaky side by {d['pooling_lifts_leaky_side_by']:+.4f} "
          f"and the clean side by {d['pooling_lifts_clean_side_by']:+.4f}")
    print(f"asymmetry {d['asymmetry']:+.4f}, against a reported optimism of "
          f"{d['reported_optimism']:+.4f}")
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
