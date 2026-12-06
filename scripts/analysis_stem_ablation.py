# -*- coding: utf-8 -*-
"""The stem-initialisation ablation: tiled kernel against tiled-and-divided.

WHY THIS EXISTS
---------------
training/encoders.py adapts the pretrained three-channel ImageNet stem to the
2.5D arm's seven channels by averaging the RGB kernels to one grayscale kernel
and tiling it across the seven inputs. It does not divide by seven. Seven
copies of one kernel, seeing seven near-identical B-scans, therefore sum to
roughly seven times the pre-activation scale the one-channel 2D arm starts at.

So Arms A and B never differed only in input dimensionality. They differed in
input dimensionality and in initial activation scale at once, and the
manuscript could only disclose that, not size it. This script sizes it.

WHAT IS COMPARED
----------------
Arm B of the frozen sweep, seed 42, ten outer folds, read from
results/crossval.csv -- the undivided stem, exactly as reported.

Against ten fits at the same arm, same seed, same folds, same protocol, with
`--divide-stem`, read from results/ablation_stem.csv. One variable differs.

The comparison is paired by fold: both sets hold out the same patient in the
same fold under the same split seed, so the per-fold difference removes the
between-patient variance that dominates everything in this cohort.

WHAT IT CANNOT SETTLE
---------------------
Ten paired folds at one seed. The interval will be wide, and a difference
whose interval contains zero means this experiment could not resolve it -- not
that the two initialisations perform alike. The point is to replace an
undisclosed confound with a measured one, under the same standard of evidence
the rest of the paper uses.

Run:
    .venv/Scripts/python.exe scripts/analysis_stem_ablation.py
"""
from __future__ import annotations

import csv
import json
import statistics
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"

ARM = "2.5D:resnet18"
SEED = "42"
N_BOOT = 10000
BOOT_SEED = 20261013          # the seed every other analysis in the paper uses

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def load(path: Path, *, expect_divide: bool) -> dict[int, float]:
    """fold -> pooled held-out Dice, for the one arm and seed under test."""
    if not path.is_file():
        raise SystemExit(f"missing {path}")
    out: dict[int, float] = {}
    for row in csv.DictReader(path.open(encoding="utf-8")):
        if row["arm"] != ARM or row["seed"] != SEED:
            continue
        # The ablation column was added with this experiment, so the frozen
        # sweep's rows predate it and carry an empty string. An empty string
        # is the undivided stem; anything else must say so explicitly.
        divided = str(row.get("divide_stem", "")).strip().lower() == "true"
        if divided != expect_divide:
            raise SystemExit(
                f"{path.name} fold {row['fold']}: divide_stem={row.get('divide_stem')!r}, "
                f"expected {expect_divide}. Refusing to mix the two "
                f"initialisations in one column.")
        fold = int(row["fold"])
        if fold in out:
            raise SystemExit(f"{path.name}: fold {fold} appears twice")
        out[fold] = float(row["test_dice_pooled"])
    return out


def paired_bootstrap(diffs: list[float]) -> tuple[float, float, float]:
    rng = np.random.default_rng(BOOT_SEED)
    arr = np.asarray(diffs, dtype=float)
    draws = rng.integers(0, len(arr), size=(N_BOOT, len(arr)))
    means = arr[draws].mean(axis=1)
    return (float(np.percentile(means, 2.5)),
            float(np.percentile(means, 97.5)),
            float((means < 0).mean()))


def main() -> int:
    undivided = load(RESULTS / "crossval.csv", expect_divide=False)
    divided = load(RESULTS / "ablation_stem.csv", expect_divide=True)

    folds = sorted(set(undivided) & set(divided))
    missing = sorted(set(undivided) ^ set(divided))
    if missing:
        print(f"WARNING: folds present in only one file: {missing}")
    if not folds:
        raise SystemExit("no folds in common; nothing to compare")

    print(f"Stem-initialisation ablation -- {ARM}, seed {SEED}, "
          f"{len(folds)} paired folds\n")
    print(f"{'fold':>5}{'undivided':>12}{'divided':>11}{'divided - undivided':>22}")
    diffs = []
    for f in folds:
        d = divided[f] - undivided[f]
        diffs.append(d)
        print(f"{f:>5}{undivided[f]:>12.4f}{divided[f]:>11.4f}{d:>+22.4f}")

    mu, md = statistics.mean(undivided[f] for f in folds), statistics.mean(
        divided[f] for f in folds)
    point = statistics.mean(diffs)
    lo, hi, below = paired_bootstrap(diffs)
    positive = sum(1 for d in diffs if d > 0)

    print(f"\n  mean pooled Dice, undivided stem : {mu:.4f}")
    print(f"  mean pooled Dice, divided stem   : {md:.4f}")
    print(f"  paired mean difference           : {point:+.4f}")
    print(f"  95% percentile CI ({N_BOOT:,} resamples): "
          f"[{lo:+.4f}, {hi:+.4f}]")
    print(f"  resamples below zero             : {below * 100:.1f}%")
    print(f"  divided higher in                : {positive} of {len(folds)} folds")

    verdict = ("inconclusive at this sample size" if lo <= 0 <= hi
               else "excludes zero")
    print(f"\n  Verdict: the interval {verdict}.")
    print("  Read against the architectural contrast the study was built to\n"
          "  test, A - B = +0.0125 Dice over three seeds, whose interval also\n"
          "  contains zero.")

    out = RESULTS / "analysis_stem_ablation.json"
    out.write_text(json.dumps({
        "arm": ARM, "seed": int(SEED), "n_folds": len(folds),
        "folds": folds,
        "mean_undivided": round(mu, 6),
        "mean_divided": round(md, 6),
        "paired_mean_difference": round(point, 6),
        "ci_lower": round(lo, 6), "ci_upper": round(hi, 6),
        "share_of_resamples_below_zero": round(below, 6),
        "divided_higher_in_folds": positive,
        "n_bootstrap": N_BOOT, "bootstrap_seed": BOOT_SEED,
        "per_fold": {str(f): {"undivided": undivided[f],
                               "divided": divided[f],
                               "difference": round(divided[f] - undivided[f], 6)}
                      for f in folds},
    }, indent=2), encoding="utf-8")
    print(f"\n  wrote {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
