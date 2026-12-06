r"""A patient-then-slice bootstrap of the leakage gap (H4).

WHY THIS EXISTS, AND WHAT IT IS NOT
-----------------------------------
The referee report of 4 November 2026 objected that the H4 interval resamples
ten fold-level gaps as if they were independent, and the supervisor's reply of
the same day instructed that the ten fits be run again with their per-slice
output saved so that a two-level bootstrap becomes computable, the result
reported whether or not the interval contains zero.

It is a POST HOC ROBUSTNESS ANALYSIS. It was specified after the results were
visible, it is reported beside the pre-specified interval of
`analysis_leakage.py` and never instead of it, and it cannot retire the frozen
endpoint. `results/leakage_2D.json` remains the record of the declared
analysis.

WHAT IT FIXES AND WHAT SURVIVES IT
----------------------------------
Fixes: sampling variation *within* a patient. The flat bootstrap treats each
fold's gap as one observation with no internal variability, when each side of
that gap is a pooled ratio over a handful of B-scans.

Survives: the overlap between folds. The outer folds reuse substantially
overlapping development cohorts -- each fit uses eight patients for gradient
training and one separate patient for inner validation -- and no resampling of
stored predictions can undo a dependence created before the predictions
existed. The instruction is explicit
that this limitation stays stated. So the interval here is wider than the flat
one and still not a confirmatory interval.

THE TWO LEVELS, AND WHY THE LEAKY SIDE IS NESTED TOO
----------------------------------------------------
The gap of one fold is pooled(leaky) - pooled(clean) on one set of weights.
The two sides have different structure and are resampled accordingly:

  clean set   11 B-scans from the ONE held-out patient. Resample 11 slices
              with replacement from those 11.

  leaky set   17 B-scans drawn from the EIGHT training patients, about two
              each. Resampling 17 slices flat would ignore that structure and
              understate the interval for exactly the reason the referee
              objects to. So its patients are drawn first, then slices within
              each drawn patient -- the same two-level scheme as the outer
              level, applied inside the fold.

  outer       Draw 10 folds with replacement from the 10. A fold is indexed
              by its held-out patient, so this is the patient level.

The two sides are resampled independently within a fold: they are different
data scored by the same weights, so there is no pairing to preserve between
them, unlike the architectural comparison where the arms share slices.

Pooled Dice over any set of slices is 2*sum(inter) / (sum(pred) + sum(gold)),
accumulated before dividing, which is what utils.metrics.pooled_dice computes.

A drawn set in which the IRF class is absent from both prediction and
annotation leaves pooled Dice undefined. That fold contributes no gap to the
resample and the occurrence is counted and reported rather than scored 1.0.

INTEGRITY GATES, BOTH FATAL
---------------------------
1. Recomputing each side's pooled Dice from the saved arrays must reproduce
   the `leaky_dice` and `clean_dice` recorded for that fold. If it does not,
   the saved predictions are not the ones that were scored and nothing below
   means anything.
2. The full-data mean gap must reproduce the recorded mean optimism. The
   recorded per-fold values are stored rounded to four decimals, so the
   tolerance is that of the rounding and not zero.

    .venv/Scripts/python.exe scripts/analysis_h4_hierarchical.py
"""
from __future__ import annotations

import argparse
import json
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

RESAMPLES = 10_000
# The seed analysis_leakage.py used, so this is the same draw asked a harder
# question rather than a search over seeds. Not an argument, for that reason.
BOOTSTRAP_SEED = 20261013
IRF = 1                           # background is class 0 and is excluded

PRED_DIR = Path("results/predictions/h4")
RUN_JSON = Path("results/leakage_2D.json")
OUT = Path("results/analysis_h4_hierarchical.json")


def counts(path: Path) -> tuple[np.ndarray, list[str]]:
    """([n_slices, 3] of (inter, pred, gold), volume_id per slice)."""
    with np.load(path) as d:
        pred, gold = d["pred"] == IRF, d["target"] == IRF
        axes = tuple(range(1, pred.ndim))
        c = np.stack([(pred & gold).sum(axis=axes),
                      pred.sum(axis=axes),
                      gold.sum(axis=axes)], axis=1).astype(np.int64)
        return c, [str(v) for v in d["volume_id"]]


def pooled(c: np.ndarray) -> float | None:
    inter, pred, gold = c.sum(axis=0)
    denom = pred + gold
    return None if denom == 0 else float(2 * inter / denom)


def by_patient(ids: list[str]) -> list[np.ndarray]:
    """Row indices grouped by volume, in a fixed order."""
    groups: dict[str, list[int]] = defaultdict(list)
    for i, v in enumerate(ids):
        groups[v].append(i)
    return [np.array(groups[v]) for v in sorted(groups)]


def draw_nested(rng, groups: list[np.ndarray]) -> np.ndarray:
    """Patients with replacement, then slices within each drawn patient."""
    taken = []
    for g in rng.integers(0, len(groups), size=len(groups)):
        block = groups[g]
        taken.append(block[rng.integers(0, len(block), size=len(block))])
    return np.concatenate(taken)


def load_folds(seed: int) -> dict:
    """{held_out: {'leaky': (counts, groups), 'clean': (counts, idx)}}"""
    folds: dict = {}
    for path in sorted(PRED_DIR.glob(f"h4_s{seed}_*_clean.npz")):
        held = path.name[len(f"h4_s{seed}_"):-len("_clean.npz")]
        leaky_path = PRED_DIR / f"h4_s{seed}_{held}_leaky.npz"
        if not leaky_path.exists():
            raise SystemExit(f"{held}: clean set saved, leaky set missing")
        clean_c, clean_ids = counts(path)
        leaky_c, leaky_ids = counts(leaky_path)
        if len(set(clean_ids)) != 1:
            raise SystemExit(f"{held}: clean set spans "
                             f"{len(set(clean_ids))} patients; it must be one")
        if held in set(leaky_ids):
            raise SystemExit(f"{held}: the held-out patient appears in its "
                             f"own leaky set, which would void the experiment")
        folds[held] = {
            "clean_counts": clean_c,
            "leaky_counts": leaky_c,
            "leaky_groups": by_patient(leaky_ids),
            "n_leaky_patients": len(set(leaky_ids)),
        }
    if not folds:
        raise SystemExit(
            f"no saved predictions for seed {seed} in {PRED_DIR}. Run:\n"
            f"  .venv/Scripts/python.exe scripts/leakage_experiment.py "
            f"--all-volumes --seed {seed} --save-predictions {PRED_DIR} "
            f"--out results/leakage_2D_s{seed}.json")
    return folds


def gate(folds: dict, recorded: dict, tol: float = 6e-4) -> list[str]:
    """Gate 1: the saved arrays must reproduce the recorded endpoints."""
    lines = []
    for held, f in sorted(folds.items()):
        r = recorded[held]
        for side, key in (("leaky", "leaky_dice"), ("clean", "clean_dice")):
            got = pooled(f[f"{side}_counts"])
            want = r[key]
            if got is None or abs(got - want) > tol:
                raise SystemExit(
                    f"{held} {side}: the saved predictions pool to "
                    f"{got if got is None else round(got, 6)} and the run "
                    f"recorded {want}. They are the same scoring of the same "
                    f"weights and must agree, so these files are not the ones "
                    f"that produced the reported result.")
        lines.append(f"  ok   {held:12} leaky {pooled(f['leaky_counts']):.4f} "
                     f"= {r['leaky_dice']}   clean "
                     f"{pooled(f['clean_counts']):.4f} = {r['clean_dice']}")
    return lines


def hierarchical(folds: dict, resamples: int, seed: int,
                 alpha: float = 0.05) -> dict:
    rng = np.random.default_rng(seed)
    names = sorted(folds)
    full = []
    for held in names:
        f = folds[held]
        full.append(pooled(f["leaky_counts"]) - pooled(f["clean_counts"]))
    point = float(st.mean(full))

    stats = np.empty(resamples)
    undefined = 0
    for r in range(resamples):
        gaps = []
        for i in rng.integers(0, len(names), size=len(names)):
            f = folds[names[i]]
            leaky = pooled(f["leaky_counts"][draw_nested(rng,
                                                         f["leaky_groups"])])
            n = len(f["clean_counts"])
            clean = pooled(f["clean_counts"][rng.integers(0, n, size=n)])
            if leaky is None or clean is None:
                undefined += 1
            else:
                gaps.append(leaky - clean)
        stats[r] = st.mean(gaps) if gaps else np.nan
    good = stats[~np.isnan(stats)]
    lo, hi = np.percentile(good, [100 * alpha / 2, 100 * (1 - alpha / 2)])

    # How marginal the bound is, not merely which side of it the interval
    # fell. An interval excludes zero exactly when this share is below
    # alpha/2, so a share of 2.9% against a 2.5% threshold is a different
    # statement from a share of 24%, and reporting only "contains zero"
    # would collapse the two.
    below = float((good < 0).mean())

    # Leave one fold out in turn. This assumes nothing about independence
    # at all, which is the point: whatever the bootstrap's units are doing,
    # a conclusion that survives every single deletion is not an artefact
    # of one patient.
    loo = {n: round(st.mean(full[:i] + full[i + 1:]), 4)
           for i, n in enumerate(names)}
    flips = [n for n, v in loo.items() if (v > 0) != (point > 0)]
    swing = max(loo, key=lambda n: abs(loo[n] - point))
    return {
        "point": round(point, 4),
        "ci_lower": round(float(lo), 4),
        "ci_upper": round(float(hi), 4),
        "share_of_resamples_below_zero": round(below, 4),
        "jackknife": {
            "leave_one_out_mean": loo,
            "min": min(loo.values()),
            "max": max(loo.values()),
            "sign_survives_every_single_deletion": not flips,
            "largest_swing_patient": swing,
            "largest_swing_mean": loo[swing],
            "share_of_the_magnitude_it_carries": round(
                1 - loo[swing] / point, 4) if point else None,
            "assumes": "nothing about independence; it is a deletion "
                       "diagnostic, not a resampling one",
        },
        "folds_with_a_positive_gap": sum(1 for g in full if g > 0),
        "per_fold_gap": {n: round(g, 4) for n, g in zip(names, full)},
        "method": "hierarchical percentile. Outer: folds (one per held-out "
                  "patient) with replacement. Inner, leaky side: its training "
                  "patients with replacement, then slices within each. Inner, "
                  "clean side: its slices with replacement.",
        "resamples": resamples,
        "n_folds": len(names),
        "resamples_used": int(good.size),
        "draws_with_the_class_absent": undefined,
        "excludes_zero": bool(lo > 0 or hi < 0),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--resamples", type=int, default=RESAMPLES)
    ap.add_argument("--seed-run", type=int, default=42,
                    help="Which fitting seed's saved predictions to analyse.")
    ap.add_argument("--run-json", type=Path, default=None,
                    help="The result file of that run; defaults by seed.")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()

    run_json = args.run_json or (
        RUN_JSON if args.seed_run == 42
        else Path(f"results/leakage_2D_s{args.seed_run}.json"))
    run = json.loads(run_json.read_text(encoding="utf-8"))
    recorded = {r["held_out_volume"]: r for r in run["runs"]}
    folds = load_folds(args.seed_run)

    print(f"-- gate 1: the saved arrays reproduce the recorded endpoints --")
    for line in gate(folds, recorded):
        print(line)

    h = hierarchical(folds, args.resamples, BOOTSTRAP_SEED)

    print()
    print("-- gate 2: the full-data mean gap reproduces the declared one --")
    declared = st.mean([r["optimism_absolute"] for r in run["runs"]
                        if r["optimism_absolute"] is not None])
    print(f"  recomputed {h['point']:+.4f}   declared {declared:+.4f}")
    if abs(h["point"] - declared) > 1e-3:
        raise SystemExit(
            f"the mean gap recomputed from the saved predictions is "
            f"{h['point']:+.6f} and the run recorded {declared:+.6f}. The "
            f"stored per-fold values are rounded to four decimals, so a "
            f"discrepancy this large is not rounding.")

    # The pre-specified interval, for the width comparison. Read rather than
    # restated, so the two cannot drift apart in the write-up.
    #
    # Only seed 42 has one. It is the declared fitting seed, and
    # leakage_2D_analysis.json is the frozen bootstrap of its ten gaps. Seeds
    # 43 and 44 were fitted on 4 November 2026 as a post-hoc extension and
    # have no pre-specified interval to be compared with; an earlier version
    # of this script compared every seed against seed 42's and stopped, which
    # was right to stop -- the guard was sound and the comparison was not.
    flat = None
    hw = h["ci_upper"] - h["ci_lower"]
    h["width"] = round(hw, 4)
    if args.seed_run == 42:
        flat_path = Path("results/leakage_2D_analysis.json")
        flat = json.loads(
            flat_path.read_text(encoding="utf-8"))["mean_optimism"]
        fw = flat["ci_upper"] - flat["ci_lower"]
        h["flat_interval"] = {"point": round(flat["point"], 4),
                              "ci_lower": round(flat["ci_lower"], 4),
                              "ci_upper": round(flat["ci_upper"], 4),
                              "width": round(fw, 4)}
        h["width_ratio"] = round(hw / fw, 3)
        h["pre_specified_excluded_zero"] = bool(
            flat["ci_lower"] > 0 or flat["ci_upper"] < 0)
        if abs(h["point"] - round(flat["point"], 4)) > 1e-3:
            raise SystemExit(
                f"this analysis puts the point estimate at {h['point']:+.4f} "
                f"and {flat_path} at {flat['point']:+.6f}. Both are the mean "
                f"of the same ten gaps and must agree.")
    record = {
        "status": "POST HOC ROBUSTNESS ANALYSIS. Specified 4 November 2026, "
                  "after the results were visible, on the supervisor's "
                  "instruction. Reported beside the pre-specified interval of "
                  "analysis_leakage.py and never instead of it.",
        "addresses": "Sampling variation within a patient, which the flat "
                     "bootstrap ignores by treating each fold's gap as one "
                     "observation.",
        "does_not_address": "The overlap between folds. The outer folds "
                            "reuse substantially overlapping development "
                            "cohorts: each fit uses eight patients for "
                            "gradient training and one separate patient "
                            "for inner validation. Predictions from "
                            "different folds are therefore statistically "
                            "dependent even though their held-out test "
                            "patients differ. "
                            "No resampling of stored predictions can undo a "
                            "dependence that existed before the predictions "
                            "did, so this interval is wider than the flat one "
                            "and still not confirmatory.",
        "fitting_seed": args.seed_run,
        "bootstrap_seed": BOOTSTRAP_SEED,
        "run_record": str(run_json),
        "hierarchical": h,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")

    print()
    print(f"  fitting seed       {args.seed_run}"
          f"{' (declared)' if args.seed_run == 42 else ' (post-hoc extension)'}")
    print(f"  point              {h['point']:+.4f}")
    if flat is not None:
        print(f"  pre-specified      [{flat['ci_lower']:+.4f}, "
              f"{flat['ci_upper']:+.4f}]  width "
              f"{h['flat_interval']['width']:.4f}  excludes zero "
              f"{h['pre_specified_excluded_zero']}")
        print(f"  hierarchical       [{h['ci_lower']:+.4f}, "
              f"{h['ci_upper']:+.4f}]  width {hw:.4f}  "
              f"{h['width_ratio']:.2f}x")
    else:
        print(f"  hierarchical       [{h['ci_lower']:+.4f}, "
              f"{h['ci_upper']:+.4f}]  width {hw:.4f}")
        print("  (no pre-specified interval: this seed was fitted post hoc)")
    print(f"  excludes zero      {h['excludes_zero']}  "
          f"({h['share_of_resamples_below_zero']:.1%} of resamples below "
          f"zero, against the 2.5% an exclusion needs)")
    j = h["jackknife"]
    print(f"  jackknife          [{j['min']:+.4f}, {j['max']:+.4f}], sign "
          f"survives every deletion: "
          f"{j['sign_survives_every_single_deletion']}")
    print(f"                     dropping {j['largest_swing_patient']} gives "
          f"{j['largest_swing_mean']:+.4f}, "
          f"{j['share_of_the_magnitude_it_carries']:.0%} of the magnitude")
    print(f"  positive gap in    {h['folds_with_a_positive_gap']} of "
          f"{h['n_folds']} folds")
    print(f"  wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
