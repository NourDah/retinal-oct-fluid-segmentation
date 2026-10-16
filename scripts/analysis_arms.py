"""The patient-level paired analysis: H1 and H2, exactly as frozen.

Every choice below was fixed on 8 October 2026, before any fit was run,
because each could otherwise be made after the fact in a way that favours a
result. This script implements that specification and takes no decision of its
own. Where the specification is silent, the script says so and stops rather
than choosing.

THE SPECIFICATION, AND WHERE EACH PART IS IMPLEMENTED
-----------------------------------------------------
  "The analysis unit is the patient."
      Each patient is the outer held-out set in exactly one fold per seed, so
      one row per (arm, seed, patient). `per_patient()`.

  "Aggregate that patient's predictions to one per-patient Dice."
      Pooled volumetric Dice, computed by the sweep and recorded as
      test_dice_pooled. NOT the mean of per-slice Dice, which is recorded
      beside it as the declared secondary, and NOT the mean of per-batch Dice,
      which the first ninety fits recorded by mistake and which this script
      refuses to read.

  "Average across the three seeds."
      Arithmetic mean of the three seed values, giving one value per patient
      per arm. The per-seed spread is reported alongside, because a patient
      whose seeds disagree widely is telling us something the mean hides.

  "Compare arms as paired per-patient differences -- ten pairs."
      `paired()`. Pairing is by patient, not by fold: a patient is the same
      patient in both arms, whereas a fold index is not necessarily the same
      patient across seeds.

  "Report the paired difference with a bootstrap confidence interval over
   patients." 10,000 resamples, the resampling unit is the patient, patients
      resampled as paired units, percentile interval two-sided 95% as primary
      with BCa beside it. `percentile_ci()` and `bca_ci()`.

  "Wilcoxon over (seed, fold) pairs is not used."
      Not implemented. Folds share training subjects, so those observations
      are not independent.

  "Estimation only. Ten patients cannot support a claim of equivalence."
      The report prints that in place of any verdict. An interval containing
      zero is an inconclusive difference at this sample size, never evidence
      that the arms perform alike.

H2 is Pareto dominance on (accuracy, peak memory), not a ratio: an arm
dominates another when it is at least as accurate at no greater peak memory.
Where neither dominates, incremental cost is reported with its uncertainty.
Memory comes from scripts/instrument_repeat.py as a median with a measured
range, because a single sweep's figure proved unstable -- and where the
memory difference lies inside that range, the protocol's own methods note
declares the comparison turns on compute instead.

Usage:
    python scripts/analysis_arms.py
    python scripts/analysis_arms.py --csv results/crossval.csv --out results/analysis_arms.json
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

from training import protocol  # noqa: E402

RESAMPLES = 10_000
# Fixed here, not passed in, so no interval can be chosen by trying seeds.
BOOTSTRAP_SEED = 20261017


def per_patient(rows: list[dict]) -> dict:
    """{arm: {patient: {"mean": v, "per_seed": {seed: v}}}} from the sweep CSV."""
    by_arm: dict = {}
    for r in rows:
        patient = r["val_groups"]
        if "|" in patient:
            raise SystemExit(
                f"fold holds {patient.count('|') + 1} held-out patients; this "
                f"analysis assumes leave-one-patient-out and will not average "
                f"across a composite held-out set.")
        value = r["test_dice_pooled"]
        if value in ("", None):
            raise SystemExit(
                f"{r['arm']} seed {r['seed']} fold {r['fold']} has no "
                f"test_dice_pooled. This CSV predates the endpoint correction; "
                f"the batch-mean column is not the frozen endpoint and will not "
                f"be substituted.")
        by_arm.setdefault(r["arm"], {}).setdefault(patient, {})[int(r["seed"])] = float(value)

    out: dict = {}
    for arm, patients in by_arm.items():
        out[arm] = {}
        for patient, seeds in patients.items():
            if len(seeds) != len(protocol.SEEDS):
                raise SystemExit(
                    f"{arm}, patient {patient}: {len(seeds)} seed value(s), "
                    f"expected {len(protocol.SEEDS)}. The analysis will not "
                    f"average over an incomplete set of seeds.")
            values = [seeds[s] for s in sorted(seeds)]
            out[arm][patient] = {
                "mean": statistics.mean(values),
                "per_seed": {str(s): seeds[s] for s in sorted(seeds)},
                "seed_spread": max(values) - min(values),
            }
    return out


def percentile_ci(values, statistic, seed: int, alpha: float = 0.05) -> dict:
    """Percentile bootstrap. The resampling unit is the paired difference."""
    rng = np.random.default_rng(seed)
    data = np.asarray(values, dtype=float)
    n = len(data)
    draws = rng.integers(0, n, size=(RESAMPLES, n))
    stats = np.array([statistic(data[row]) for row in draws])
    lo, hi = np.percentile(stats, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return {"point": float(statistic(data)), "ci_lower": float(lo),
            "ci_upper": float(hi), "method": "percentile",
            "resamples": RESAMPLES, "n_units": n,
            "excludes_zero": bool(lo > 0 or hi < 0)}


def bca_ci(values, seed: int, alpha: float = 0.05) -> dict:
    """BCa, reported BESIDE the percentile interval and never instead of it.

    The protocol prefers percentile as primary because the acceleration term
    BCa depends on is itself estimated by jackknife from ten points, which is
    not reliable; reporting both and preferring the simpler is more honest
    than choosing the narrower after seeing them.
    """
    from scipy.stats import norm                       # noqa: PLC0415

    rng = np.random.default_rng(seed)
    data = np.asarray(values, dtype=float)
    n = len(data)
    theta = float(np.mean(data))
    boots = np.array([float(np.mean(data[row]))
                      for row in rng.integers(0, n, size=(RESAMPLES, n))])

    # Bias correction: how much of the bootstrap distribution falls below the
    # observed statistic.
    proportion = float(np.mean(boots < theta))
    if proportion in (0.0, 1.0):
        return {"point": theta, "ci_lower": None, "ci_upper": None,
                "method": "BCa", "note": "degenerate: bootstrap distribution "
                                          "entirely on one side of the estimate"}
    z0 = float(norm.ppf(proportion))

    # Acceleration from the jackknife.
    jack = np.array([float(np.mean(np.delete(data, i))) for i in range(n)])
    centred = jack.mean() - jack
    denominator = 6.0 * (float(np.sum(centred ** 2)) ** 1.5)
    a = float(np.sum(centred ** 3) / denominator) if denominator else 0.0

    out = {}
    for tail, q in (("ci_lower", alpha / 2), ("ci_upper", 1 - alpha / 2)):
        z = norm.ppf(q)
        adjusted = z0 + (z0 + z) / (1 - a * (z0 + z))
        out[tail] = float(np.percentile(boots, 100 * float(norm.cdf(adjusted))))
    out.update({"point": theta, "method": "BCa", "z0": z0, "acceleration": a})
    return out


def paired(by_patient: dict, arm_a: str, arm_b: str) -> dict:
    """arm_b minus arm_a, per patient, with both intervals."""
    patients = sorted(set(by_patient[arm_a]) & set(by_patient[arm_b]))
    missing = (set(by_patient[arm_a]) | set(by_patient[arm_b])) - set(patients)
    if missing:
        raise SystemExit(f"patients present in only one arm: {sorted(missing)}")
    differences = [by_patient[arm_b][p]["mean"] - by_patient[arm_a][p]["mean"]
                   for p in patients]
    result = {
        "arm_a": arm_a, "arm_b": arm_b, "n_patients": len(patients),
        "patients": patients,
        "per_patient": {p: {
            arm_a: round(by_patient[arm_a][p]["mean"], 6),
            arm_b: round(by_patient[arm_b][p]["mean"], 6),
            "difference": round(d, 6),
        } for p, d in zip(patients, differences)},
        "mean_difference": percentile_ci(differences, np.mean, BOOTSTRAP_SEED),
        "median_difference": percentile_ci(differences, np.median, BOOTSTRAP_SEED),
        "n_favouring_b": sum(1 for d in differences if d > 0),
        "sd_difference": statistics.stdev(differences) if len(differences) > 2 else None,
    }
    try:
        result["mean_difference_bca"] = bca_ci(differences, BOOTSTRAP_SEED)
    except ImportError:
        result["mean_difference_bca"] = {"method": "BCa", "note": "scipy "
                                          "unavailable; percentile only"}
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                  formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", type=Path, default=Path("results/crossval.csv"))
    ap.add_argument("--memory", type=Path,
                    default=Path("results/instrument_repeat.csv"))
    ap.add_argument("--out", type=Path, default=Path("results/analysis_arms.json"))
    args = ap.parse_args()

    rows = list(csv.DictReader(args.csv.open(newline="", encoding="utf-8")))
    if not rows:
        raise SystemExit(f"{args.csv} holds no rows.")
    if "test_dice_pooled" not in rows[0]:
        raise SystemExit(
            f"{args.csv} has no test_dice_pooled column, so it predates the "
            f"endpoint correction. The frozen primary endpoint is pooled "
            f"per-patient Dice and no other column substitutes for it.")

    by_patient = per_patient(rows)
    arms = sorted(by_patient)

    print("=" * 78)
    print("  PATIENT-LEVEL PAIRED ANALYSIS -- H1 and H2, as frozen 8 October 2026")
    print("=" * 78)
    print(f"  {args.csv}, {len(rows)} fit(s), {protocol.summary()}")
    print(f"  endpoint: pooled volumetric per-patient IRF Dice, "
          f"averaged over seeds {list(protocol.SEEDS)}")
    print(f"  bootstrap: {RESAMPLES:,} resamples, patients resampled as paired "
          f"units, seed {BOOTSTRAP_SEED}")
    print()

    # ---- per-patient values, all of them, as the protocol requires ------
    patients = sorted(by_patient[arms[0]])
    print("  Per-patient pooled Dice (mean of three seeds; spread across seeds)")
    header = "  " + "patient".ljust(12) + "".join(a.rjust(22) for a in arms)
    print(header)
    print("  " + "-" * (len(header) - 2))
    for p in patients:
        line = "  " + p.ljust(12)
        for a in arms:
            v = by_patient[a][p]
            line += f"{v['mean']:.4f} (±{v['seed_spread'] / 2:.3f})".rjust(22)
        print(line)
    print("  " + "-" * (len(header) - 2))
    line = "  " + "mean".ljust(12)
    for a in arms:
        line += f"{statistics.mean(by_patient[a][p]['mean'] for p in patients):.4f}".rjust(22)
    print(line)
    print()

    # ---- paired comparisons --------------------------------------------
    comparisons = {}
    for arm_a, arm_b in itertools.combinations(arms, 2):
        key = f"{arm_b} minus {arm_a}"
        comparisons[key] = paired(by_patient, arm_a, arm_b)
        c = comparisons[key]
        m, bca = c["mean_difference"], c.get("mean_difference_bca", {})
        print(f"  {key}")
        print(f"    mean paired difference  {m['point']:+.4f}   "
              f"95% percentile CI [{m['ci_lower']:+.4f}, {m['ci_upper']:+.4f}]")
        if bca.get("ci_lower") is not None:
            print(f"    {'':<24}{'':<9}   95% BCa CI        "
                  f"[{bca['ci_lower']:+.4f}, {bca['ci_upper']:+.4f}]")
        print(f"    median difference       {c['median_difference']['point']:+.4f}   "
              f"95% percentile CI [{c['median_difference']['ci_lower']:+.4f}, "
              f"{c['median_difference']['ci_upper']:+.4f}]")
        print(f"    favours {arm_b} in {c['n_favouring_b']} of {c['n_patients']} "
              f"patients; interval {'excludes' if m['excludes_zero'] else 'includes'} zero")
        print()

    # ---- H2: Pareto dominance on (accuracy, peak memory) ---------------
    memory = {}
    if args.memory.is_file():
        mrows = list(csv.DictReader(args.memory.open(newline="", encoding="utf-8")))
        for arm in arms:
            peaks = [float(r["host_peak_mb"]) for r in mrows if r["arm"] == arm]
            if peaks:
                memory[arm] = {"median": statistics.median(peaks),
                                "min": min(peaks), "max": max(peaks),
                                "n_repeats": len(peaks)}

    print("  H2 -- Pareto dominance on (accuracy, peak resident memory)")
    if not memory:
        print(f"    no instrument repeat at {args.memory}; memory comparison "
              f"withheld rather than taken from the sweep's single figures, "
              f"which proved unstable by up to 203 MB on an identical fit.")
    else:
        for arm in arms:
            acc = statistics.mean(by_patient[arm][p]["mean"] for p in patients)
            m = memory[arm]
            print(f"    {arm:<16} Dice {acc:.4f}   peak {m['median']:.1f} MB "
                  f"(range {m['min']:.1f}-{m['max']:.1f}, n={m['n_repeats']})")
        print()
        for arm_a, arm_b in itertools.permutations(arms, 2):
            acc_a = statistics.mean(by_patient[arm_a][p]["mean"] for p in patients)
            acc_b = statistics.mean(by_patient[arm_b][p]["mean"] for p in patients)
            mem_a, mem_b = memory[arm_a]["median"], memory[arm_b]["median"]
            # A difference smaller than the instrument's own range is not a
            # difference the instrument can see.
            noise = max(memory[arm_a]["max"] - memory[arm_a]["min"],
                        memory[arm_b]["max"] - memory[arm_b]["min"])
            if acc_a >= acc_b and mem_a <= mem_b and (mem_b - mem_a) > noise:
                print(f"    {arm_a} dominates {arm_b}: at least as accurate, "
                      f"{mem_b - mem_a:.1f} MB less memory")
        print()
        print("    Where the memory difference lies inside the instrument's own")
        print("    range, no dominance is claimed and the protocol's methods note")
        print("    applies: the comparison turns on compute instead.")

    print()
    print("  INTERPRETATION, as frozen: estimation only. Ten patients cannot")
    print("  support a claim of equivalence, so an interval containing zero is")
    print("  an inconclusive difference at this sample size and is never to be")
    print("  written as evidence that the arms perform alike.")

    args.out.write_text(json.dumps({
        "source": str(args.csv), "protocol": protocol.as_dict(),
        "endpoint": "pooled volumetric per-patient IRF Dice, mean of three seeds",
        "bootstrap_seed": BOOTSTRAP_SEED, "resamples": RESAMPLES,
        "per_patient": {a: by_patient[a] for a in arms},
        "comparisons": comparisons,
        "memory": memory,
        "interpretation": ("Estimation only. An interval containing zero is "
                            "inconclusive at n=10, never evidence of equivalence."),
    }, indent=2), encoding="utf-8")
    print(f"\n  Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
