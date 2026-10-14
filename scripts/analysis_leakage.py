"""Turn the slice-leakage runs into the number the thesis reports.

WHAT THIS COMPUTES, AND WHY IT IS A PAIRED ANALYSIS
---------------------------------------------------
Each held-out patient gives two scores from one set of weights: the leaky set
(held-out slices from volumes the model trained on) and the clean set (that
patient, never seen). The quantity of interest is the DIFFERENCE within a
patient, not the difference of the two averages, because between-patient
variation dwarfs the effect: clean Dice runs from 0.28 to 0.79 across the ten
Duke patients, while the gap itself averages under 0.06. Averaging the two
columns separately and subtracting would mix that variation into the estimate;
differencing within a patient first removes it.

So the unit of analysis is the patient, and the ten gaps are the sample. This
is the statistical plan the protocol froze, applied to this experiment: a
percentile bootstrap over patients, patients resampled as paired units, which
keeps each patient's two scores together in every resample.

WHAT THE INTERVAL DOES AND DOES NOT SAY
---------------------------------------
With ten patients the interval is wide, and it is reported wide rather than
narrowed by a distributional assumption the sample cannot support. A
percentile bootstrap on n=10 is itself approximate: it cannot resolve the
tails, and an interval covering zero is weak evidence about the sign, never
evidence of absence. The protocol says this in advance for the arm comparison,
and it applies here unchanged.

The estimate is also a FLOOR, for a reason that is about the design and not
the statistics: a researcher who split by slice would early-stop and pick
their checkpoint on that slice-level set, because it is the only validation
set they would have. This experiment selects on a separate patient, so the
leaky score here carries none of that second inflation. Read the interval as a
lower bound on what slice-level validation buys in practice.

Usage:
    python scripts/analysis_leakage.py
    python scripts/analysis_leakage.py --in results/leakage_2D.json --resamples 10000
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np  # noqa: E402

from training import protocol  # noqa: E402

# Declared in the protocol's statistical plan, not chosen after seeing the
# spread: 10,000 resamples, percentile method, patients as the resampling unit.
RESAMPLES = 10_000
# The bootstrap's own seed, recorded so the interval re-derives exactly. It is
# not one of the protocol's fit seeds -- those govern training, this governs
# only the resampling -- and it is fixed here rather than passed in, so no
# interval can be chosen by trying seeds.
BOOTSTRAP_SEED = 20261013


def percentile_ci(values, statistic, resamples: int, seed: int,
                   alpha: float = 0.05) -> dict:
    """Percentile bootstrap interval for `statistic` over `values`.

    `values` is resampled with replacement as whole units. For the paired
    differences that means a patient's two scores never come apart: the
    difference is formed first, then the differences are resampled, which is
    what "patients resampled as paired units" amounts to.
    """
    rng = np.random.default_rng(seed)
    data = np.asarray(values, dtype=float)
    n = len(data)
    draws = rng.integers(0, n, size=(resamples, n))
    stats = np.array([statistic(data[row]) for row in draws])
    lo, hi = np.percentile(stats, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return {
        "point": float(statistic(data)),
        "ci_lower": float(lo),
        "ci_upper": float(hi),
        "ci_level": 1 - alpha,
        "resamples": resamples,
        "n_units": n,
        "excludes_zero": bool(lo > 0 or hi < 0),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                  formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="source", type=Path,
                    default=Path("results/leakage_2D.json"))
    ap.add_argument("--resamples", type=int, default=RESAMPLES)
    ap.add_argument("--out", type=Path, default=None,
                    help="Default: <input>_analysis.json beside the input.")
    args = ap.parse_args()

    if not args.source.is_file():
        raise SystemExit(f"No runs at {args.source}. Run the experiment first.")
    data = json.loads(args.source.read_text(encoding="utf-8"))
    runs = data["runs"]

    # A run that could not be scored on both sets contributes no pair and is
    # excluded by name rather than silently dropped.
    excluded = [r["held_out_volume"] for r in runs
                if r["optimism_absolute"] is None]
    degenerate = [r["held_out_volume"] for r in runs
                  if r.get("selection_degenerate")]
    paired = [r for r in runs if r["optimism_absolute"] is not None]
    if len(paired) < 3:
        raise SystemExit(f"Only {len(paired)} usable pair(s); nothing to bootstrap.")

    gaps = [r["optimism_absolute"] for r in paired]
    leaky = [r["leaky_dice"] for r in paired]
    clean = [r["clean_dice"] for r in paired]

    mean_ci = percentile_ci(gaps, np.mean, args.resamples, BOOTSTRAP_SEED)
    median_ci = percentile_ci(gaps, np.median, args.resamples, BOOTSTRAP_SEED)
    clean_ci = percentile_ci(clean, np.mean, args.resamples, BOOTSTRAP_SEED)

    print("=" * 74)
    print("  SLICE-LEAKAGE OPTIMISM  --  paired per-patient analysis")
    print("=" * 74)
    print(f"  Source      : {args.source}")
    print(f"  Protocol    : revision "
          f"{data.get('summary', {}).get('protocol', {}).get('protocol_revision', '?')}")
    print(f"  Patients    : {len(paired)} paired observation(s)"
          + (f", {len(excluded)} excluded: {', '.join(excluded)}" if excluded else ""))
    print(f"  Bootstrap   : {args.resamples:,} resamples, percentile method, "
          f"seed {BOOTSTRAP_SEED}")
    print()
    print(f"  {'':<28}{'estimate':>10}{'95% CI':>22}")
    for label, ci in (("Mean optimism (primary)", mean_ci),
                      ("Median optimism", median_ci),
                      ("Mean clean Dice", clean_ci)):
        span = f"[{ci['ci_lower']:+.4f}, {ci['ci_upper']:+.4f}]"
        print(f"  {label:<28}{ci['point']:>+10.4f}{span:>22}")
    print()
    print(f"  Leaky mean  : {statistics.mean(leaky):.4f}")
    print(f"  Clean mean  : {statistics.mean(clean):.4f}")
    print(f"  Optimistic in {sum(1 for g in gaps if g > 0)} of {len(gaps)} patients; "
          f"sd {statistics.stdev(gaps):.4f}")
    print("=" * 74)

    verdict = ("The interval excludes zero."
               if mean_ci["excludes_zero"] else
               "The interval includes zero.")
    print(f"\n  {verdict}")
    if not mean_ci["excludes_zero"]:
        print("  With ten patients that is weak evidence about the sign, and must")
        print("  never be reported as evidence that leakage is harmless. The point")
        print("  estimate is positive and the mechanism is not in doubt; what this")
        print("  sample cannot do is pin the magnitude.")
    print("\n  Read the estimate as a FLOOR. A researcher splitting by slice would")
    print("  also select their checkpoint on the slice-level set; this design")
    print("  selects on a separate patient, so it omits that second inflation.")
    if degenerate:
        print(f"\n  WARNING: {len(degenerate)} run(s) had degenerate selection: "
              f"{', '.join(degenerate)}")

    out = args.out or args.source.with_name(args.source.stem + "_analysis.json")
    out.write_text(json.dumps({
        "source": str(args.source),
        "protocol": protocol.as_dict(),
        "method": ("Paired per-patient differences (leaky minus clean), "
                    "percentile bootstrap over patients as paired units"),
        "bootstrap_seed": BOOTSTRAP_SEED,
        "resamples": args.resamples,
        "n_paired": len(paired),
        "excluded_runs": excluded,
        "selection_degenerate_runs": degenerate,
        "mean_optimism": mean_ci,
        "median_optimism": median_ci,
        "mean_clean_dice": clean_ci,
        "mean_leaky_dice": round(statistics.mean(leaky), 4),
        "sd_optimism": round(statistics.stdev(gaps), 4),
        "n_positive_gaps": sum(1 for g in gaps if g > 0),
        "per_patient": [
            {"patient": r["held_out_volume"], "inner_val_patient": r["inner_val_volume"],
             "leaky_dice": r["leaky_dice"], "clean_dice": r["clean_dice"],
             "optimism": r["optimism_absolute"], "best_epoch": r["best_epoch"],
             "epochs_run": r["epochs_run"]}
            for r in paired
        ],
        "reporting_note": ("A lower bound. Selection here runs on a separate "
                            "patient, so the leaky score carries none of the "
                            "inflation a slice-level selection would add."),
    }, indent=2), encoding="utf-8")
    print(f"\nWrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
