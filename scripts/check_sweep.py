"""Engineering completion check for a finished arm. Not an analysis.

WHAT THIS IS FOR
----------------
The protocol requires each arm to be checked for engineering completion before
the next, more expensive arm starts, and it requires that check to be separate
from any reading of the results. So this script reports structure, the stopping
rule, isolation and protocol compliance -- and deliberately prints no Dice. A
completion check that showed the scores would be an unblinded peek at the
comparison, and the whole point of running the arms in sequence is that the
later ones are not chosen in light of the earlier ones.

WHY IT IS A SCRIPT AND NOT A FEW LINES AT THE PROMPT
----------------------------------------------------
It was a few lines at the prompt, and they encoded the stopping rule wrongly:
`epochs_run == best_epoch + patience`. That holds only while the minimum-epoch
clause does not bind. A fit whose best epoch is 4 cannot stop at 19, because
the protocol forbids stopping before 20, so it runs to 20 and the naive check
calls it a violation. Arm A passed that check by luck -- its earliest selected
epoch was 7, so the clamp never bound -- and Arm B appeared to fail. The rule
is max(best_epoch + patience, min_epochs), it is written once here, and it is
read from training/protocol.py rather than retyped.

Usage:
    python scripts/check_sweep.py --arm 2.5D:resnet18
    python scripts/check_sweep.py                      # every arm in the CSV

Exit status is 1 if any check fails, so this can gate the next arm.
"""
from __future__ import annotations

import argparse
import csv
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from training import protocol  # noqa: E402


def check_arm(rows: list[dict], arm: str, *, n_seeds: int, n_folds: int,
               epochs_max: int, patience: int, min_epochs: int) -> list[tuple]:
    """Return [(passed, label, detail)] for one arm's rows."""
    out = []

    def chk(label, cond, detail):
        out.append((bool(cond), label, detail))

    expected = n_seeds * n_folds
    chk("fit count", len(rows) == expected, f"{len(rows)} of {expected}")

    pairs = {(r["seed"], r["fold"]) for r in rows}
    seeds = sorted({r["seed"] for r in rows})
    folds = sorted({int(r["fold"]) for r in rows})
    chk("coverage", len(pairs) == expected and len(seeds) == n_seeds
        and len(folds) == n_folds,
        f"{len(seeds)} seed(s) x {len(folds)} fold(s), {len(pairs)} unique (seed, fold)")

    # A patient must be the outer test set exactly once per seed, or the
    # leave-one-patient-out design is not what it claims.
    per_seed = {}
    for r in rows:
        per_seed.setdefault(r["seed"], []).append(r["val_groups"])
    repeated = {s: [g for g in set(v) if v.count(g) > 1] for s, v in per_seed.items()}
    chk("each patient held out once per seed",
        not any(repeated.values()),
        "; ".join(f"{s}: {g}" for s, g in repeated.items() if g) or "no repeats")

    degenerate = [r for r in rows if r["selection_degenerate"].lower() == "true"]
    chk("no degenerate selection", not degenerate, str(len(degenerate)))

    at_cap = [r for r in rows if int(r["epochs_run"]) >= epochs_max]
    chk(f"none at the {epochs_max}-epoch cap", not at_cap,
        f"{len(at_cap)}; max epochs_run {max(int(r['epochs_run']) for r in rows)}")

    # The frozen stopping rule. Not best_epoch + patience: the minimum-epoch
    # clause overrides it for a run that peaks very early.
    off_rule = [r for r in rows
                if int(r["epochs_run"]) != max(int(r["best_epoch"]) + patience,
                                                min_epochs)]
    chk("stopping rule exact (max(best + patience, min))",
        not off_rule,
        f"{len(rows) - len(off_rule)} of {len(rows)} obey it"
        + ("" if not off_rule else
           "; off: " + ", ".join(f"seed {r['seed']} fold {r['fold']} "
                                  f"(best {r['best_epoch']}, ran {r['epochs_run']})"
                                  for r in off_rule[:4])))

    chk("every fit process-isolated",
        {r["isolated"] for r in rows} == {"True"},
        str({r["isolated"] for r in rows}))

    frozen = protocol.as_dict()
    drift = []
    for column, key in (("img_size", "img_size"), ("num_classes", "num_classes"),
                        ("batch_size", "batch_size"), ("accum_steps", "accum_steps"),
                        ("k_slices", "k_slices")):
        seen = {r[column] for r in rows}
        if seen != {str(frozen[key])}:
            drift.append(f"{column}={sorted(seen)} (protocol {frozen[key]})")
    chk("on protocol", not drift, "; ".join(drift) or
        f"{frozen['img_size']} px, {frozen['num_classes']} classes, "
        f"batch {frozen['batch_size']}x{frozen['accum_steps']}, K {frozen['k_slices']}")

    # Wall-clock contamination, judged per fit against the arm's own median.
    #
    # The first version compared the arm's RANGE against a fixed 3 s and was
    # wrong twice over. The threshold does not scale: arm C costs 2.2 times
    # arm A per epoch, so its absolute spread is naturally wider, and arm C
    # duly "failed" at a spread of 8.18 s while 29 of its 30 fits sat inside a
    # 5% band. And a range test condemns a whole arm for one bad fit instead of
    # naming it, which is useless -- the actionable answer is which fit to
    # re-run, since a contaminated fit needs only its wall-clock replaced.
    #
    # A fit more than 15% above its arm's median was competing with something
    # for the host. On a quiet machine the fits cluster far tighter than that:
    # arms A and B had no fit outside the band at all, and arm C's 29 clean
    # fits spanned 5.2%.
    per_epoch = {(r["seed"], r["fold"]): float(r["seconds"]) / int(r["epochs_run"])
                 for r in rows}
    median = statistics.median(per_epoch.values())
    slow = {k: v for k, v in per_epoch.items() if v > median * 1.15}
    clean = [v for v in per_epoch.values() if v <= median * 1.15]
    chk("wall-clock uncontaminated", not slow,
        f"median {median:.2f} s/epoch, {len(clean)} fit(s) within 15% of it "
        f"spanning {max(clean) - min(clean):.2f} s"
        + ("" if not slow else "; SLOW: " + ", ".join(
            f"seed {s} fold {f} at {v:.2f} (+{100 * (v / median - 1):.0f}%)"
            for (s, f), v in sorted(slow.items(), key=lambda kv: -kv[1]))))

    return out


def summarise(rows: list[dict]) -> str:
    ep = [int(r["epochs_run"]) for r in rows]
    be = [int(r["best_epoch"]) for r in rows]
    pk = [float(r["host_peak_mb"]) for r in rows]
    spe = [float(r["seconds"]) / int(r["epochs_run"]) for r in rows]
    return (f"    epochs_run {min(ep)}-{max(ep)} (mean {statistics.mean(ep):.1f})"
            f"   best_epoch {min(be)}-{max(be)} (mean {statistics.mean(be):.1f})\n"
            f"    peak {min(pk):.1f}-{max(pk):.1f} MB (mean {statistics.mean(pk):.1f})"
            f"   {statistics.mean(spe):.2f} s/epoch"
            f"   {sum(float(r['seconds']) for r in rows) / 3600:.2f} h total")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                  formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", type=Path, default=Path("results/crossval.csv"))
    ap.add_argument("--arm", default=None, help="Default: every arm present.")
    ap.add_argument("--seeds", type=int, default=len(protocol.SEEDS))
    ap.add_argument("--folds", type=int, default=10)
    ap.add_argument("--epochs-max", type=int, default=protocol.EPOCHS_MAX)
    ap.add_argument("--patience", type=int, default=protocol.PATIENCE)
    ap.add_argument("--min-epochs", type=int, default=protocol.MIN_EPOCHS)
    args = ap.parse_args()

    if not args.csv.is_file():
        raise SystemExit(f"No sweep results at {args.csv}.")
    all_rows = list(csv.DictReader(args.csv.open(newline="", encoding="utf-8")))
    if not all_rows:
        raise SystemExit(f"{args.csv} holds no rows.")

    arms = [args.arm] if args.arm else sorted({r["arm"] for r in all_rows})
    print("=" * 76)
    print("  SWEEP ENGINEERING CHECK -- structure and compliance only, no scores")
    print("=" * 76)
    print(f"  {args.csv}, {len(all_rows)} row(s), {protocol.summary()}")

    failed_any = False
    for arm in arms:
        rows = [r for r in all_rows if r["arm"] == arm]
        if not rows:
            print(f"\n  {arm}: no rows")
            failed_any = True
            continue
        print(f"\n  {arm}")
        results = check_arm(rows, arm, n_seeds=args.seeds, n_folds=args.folds,
                             epochs_max=args.epochs_max, patience=args.patience,
                             min_epochs=args.min_epochs)
        for passed, label, detail in results:
            print(f"    [{'PASS' if passed else 'FAIL'}] {label}: {detail}")
            failed_any |= not passed
        print(summarise(rows))

    print()
    print("=" * 76)
    print("  RESULT:", "FAIL" if failed_any else "PASS")
    print("=" * 76)
    if not failed_any:
        print("\n  Engineering completion only. No Dice was read, and nothing here")
        print("  licenses a comparative claim -- that waits for the patient-level")
        print("  paired analysis once every arm is in.")
    return 1 if failed_any else 0


if __name__ == "__main__":
    raise SystemExit(main())
