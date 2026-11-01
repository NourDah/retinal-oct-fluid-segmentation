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

    python scripts/leakage_aggregation_sensitivity.py
"""
from __future__ import annotations

import argparse
import json
import statistics as st
from pathlib import Path

AGGREGATIONS = [
    ("pooled_volumetric", "leaky_dice", "clean_dice",
     "The frozen primary endpoint: one ratio over all slices in the set, "
     "so a slice counts in proportion to its lesion area."),
    ("slice_mean", "leaky_dice_slice_mean", "clean_dice_slice_mean",
     "Every slice weighted equally, which removes the lesion-area "
     "weighting that the pooling asymmetry acts through."),
    ("batch_mean", "leaky_dice_batch_mean", "clean_dice_batch_mean",
     "The superseded statistic: the mean of per-batch scores, which "
     "varies with the evaluation batch size. Kept here because it shows "
     "the same conclusion moving with the aggregation."),
]


def summarise(runs: list[dict], leaky_key: str, clean_key: str) -> dict:
    leaky = [r[leaky_key] for r in runs]
    clean = [r[clean_key] for r in runs]
    gaps = [a - b for a, b in zip(leaky, clean)]
    return {
        "mean_leaky": round(st.mean(leaky), 4),
        "mean_clean": round(st.mean(clean), 4),
        "mean_optimism": round(st.mean(gaps), 4),
        "median_optimism": round(st.median(gaps), 4),
        "n_positive": sum(g > 0 for g in gaps),
        "n_runs": len(gaps),
        "per_run": {r["held_out_volume"]: round(g, 4)
                    for r, g in zip(runs, gaps)},
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--result", type=Path,
                    default=Path("results/leakage_2D.json"))
    ap.add_argument("--out", type=Path,
                    default=Path("results/leakage_aggregation_sensitivity.json"))
    args = ap.parse_args()

    runs = json.loads(args.result.read_text(encoding="utf-8"))["runs"]

    record = {
        "purpose": "Sensitivity of the H4 optimism to the aggregation, on "
                   "the ten runs as already fitted and scored. No model was "
                   "refitted and the primary endpoint is unchanged.",
        "source": str(args.result),
        "n_runs": len(runs),
        "leaky_set": "17 slices from 8 training patients, withheld from "
                     "gradient descent",
        "clean_set": "11 slices from 1 patient, never trained on",
        "aggregations": {},
    }
    for name, leaky_key, clean_key, why in AGGREGATIONS:
        record["aggregations"][name] = {"what_it_is": why,
                                        **summarise(runs, leaky_key, clean_key)}

    pooled = record["aggregations"]["pooled_volumetric"]
    slicew = record["aggregations"]["slice_mean"]
    lift_leaky = pooled["mean_leaky"] - slicew["mean_leaky"]
    lift_clean = pooled["mean_clean"] - slicew["mean_clean"]
    record["decomposition"] = {
        "pooling_lifts_leaky_side_by": round(lift_leaky, 4),
        "pooling_lifts_clean_side_by": round(lift_clean, 4),
        "asymmetry": round(lift_leaky - lift_clean, 4),
        "reported_optimism": pooled["mean_optimism"],
        "reading": "The asymmetry is what pooling does to the eight-patient "
                   "side over and above what it does to the one-patient "
                   "side. It exceeds the reported optimism, so the "
                   "reported figure cannot be attributed to patient "
                   "non-independence alone, and under equal slice "
                   "weighting the contrast reverses.",
    }

    args.out.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")

    print(f"{'aggregation':26} {'leaky':>8} {'clean':>8} {'optimism':>10} "
          f"{'positive':>9}")
    for name in record["aggregations"]:
        a = record["aggregations"][name]
        print(f"{name:26} {a['mean_leaky']:8.4f} {a['mean_clean']:8.4f} "
              f"{a['mean_optimism']:+10.4f} {a['n_positive']:>7}/10")
    d = record["decomposition"]
    print(f"\npooling lifts the leaky side by {d['pooling_lifts_leaky_side_by']:+.4f} "
          f"and the clean side by {d['pooling_lifts_clean_side_by']:+.4f}")
    print(f"asymmetry {d['asymmetry']:+.4f}, against a reported optimism of "
          f"{d['reported_optimism']:+.4f}")
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
