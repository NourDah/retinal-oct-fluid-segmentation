"""Measure the instrument, not the architectures.

WHAT THIS IS FOR
----------------
Peak resident memory is H2's endpoint and per-epoch wall-clock is its declared
discriminator when memory does not separate two arms. Both turned out to be
less stable than the sweep's own rows suggest, and in ways that a single
measurement cannot reveal:

* An identical Arm C fit reported 1728.5 MB and later 1525.9 MB -- a 203 MB,
  12% difference on weights that came back bit-identical.
* Arm B's peak read 1002.3 MB in one sweep and 993.5 in the next, moving the
  2.5D-over-2D difference from +10.4 MB to +2.5 MB.
* Per-epoch cost is bimodal. The host throttles after about three hours of
  sustained load: Arm A ran 18 fits at 15.36 s/epoch and 12 at 19.27, and
  comparing its cool median against Arm B's fully throttled one made Arm B
  look +53.7% more expensive where a matched comparison gives +22.5%.

So the figures need an uncertainty, and the uncertainty has to be measured
rather than argued. This repeats ONE identical fit per arm several times and
reports the median with the full range, which is what the supervisor
authorised on 15 October 2026.

WHY THE REPEATS ARE INTERLEAVED
-------------------------------
A, B, C, A, B, C ... rather than five of A, then five of B. Running one arm to
completion before starting the next is what produced the thermal confound in
the first place: whichever arm goes first is measured on a cool host and every
later arm on a throttled one, so the arm order becomes part of the result.
Interleaving spreads each arm across the same thermal range, so a difference
between arms cannot be a difference in when they ran.

This is also why no fit here is discarded for being slow. A spread caused by
the host's own thermal behaviour is the quantity being measured, not
contamination to be cleaned away.

WHAT IT DOES NOT DO
-------------------
It changes no endpoint, no hypothesis and no result. It re-runs fits that have
already been run, writes to its own CSV, and saves no predictions -- the
sweep's predictions are already archived and must not be overwritten. The fits
are deterministic, so every repeat of a given arm must return the same Dice
and the same selected epoch; if one does not, something is wrong with the
pipeline rather than with the host, and that is worth knowing too.

Usage:
    python scripts/instrument_repeat.py --repeats 5
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training import protocol  # noqa: E402

RESULT_SENTINEL = "__FIT_RESULT__"
DRIVER = Path(__file__).resolve().parent / "crossval_cli.py"

COLUMNS = ["repeat", "order", "arm", "seed", "fold", "host_peak_mb",
           "host_delta_mb", "host_peak_os_mb", "seconds", "epochs_run",
           "best_epoch", "seconds_per_epoch", "test_dice_pooled",
           "inner_val_dice", "started_utc", "finished_utc"]


def run_fit(arm: str, seed: int, fold: int, scratch: Path) -> dict:
    """One fit in its own process, exactly as the sweep runs them."""
    cmd = [sys.executable, "-u", str(DRIVER), "--worker", "--arm", arm,
           "--seed", str(seed), "--fold", str(fold),
           "--predictions-dir", ""]
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    proc = subprocess.run(cmd, capture_output=True, text=True)
    line = next((l for l in proc.stdout.splitlines()
                 if l.startswith(RESULT_SENTINEL)), None)
    if proc.returncode != 0 or line is None:
        tail = "\n      ".join((proc.stderr or "").strip().splitlines()[-5:])
        raise SystemExit(f"fit failed (exit {proc.returncode}):\n      {tail}")
    row = json.loads(line[len(RESULT_SENTINEL):])
    row["started_utc"] = started
    return row


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                  formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--seed", type=int, default=protocol.SEEDS[0])
    ap.add_argument("--fold", type=int, default=0)
    ap.add_argument("--out", type=Path, default=Path("results/instrument_repeat.csv"))
    args = ap.parse_args()

    arms = [f"{mode}:{encoder}" for _, mode, encoder in protocol.ARMS]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    scratch = args.out.parent / "_instrument_scratch"

    print("=" * 78)
    print("  INSTRUMENT REPEAT -- measuring the measurement, not the arms")
    print("=" * 78)
    print(f"  {protocol.summary()}")
    print(f"  {args.repeats} repeat(s) x {len(arms)} arm(s), interleaved, "
          f"seed {args.seed} fold {args.fold}")
    print(f"  no predictions written; the sweep's archive is not touched")
    print()

    rows: list[dict] = []
    order = 0
    started = time.time()
    for repeat in range(1, args.repeats + 1):
        for arm in arms:
            order += 1
            print(f"  [{order}/{args.repeats * len(arms)}] repeat {repeat}, "
                  f"{arm} ...", end=" ", flush=True)
            row = run_fit(arm, args.seed, args.fold, scratch)
            spe = float(row["seconds"]) / int(row["epochs_run"])
            rows.append({
                "repeat": repeat, "order": order, "arm": arm,
                "seed": args.seed, "fold": args.fold,
                "host_peak_mb": row["host_peak_mb"],
                "host_delta_mb": row["host_delta_mb"],
                "host_peak_os_mb": row["host_peak_os_mb"],
                "seconds": row["seconds"], "epochs_run": row["epochs_run"],
                "best_epoch": row["best_epoch"],
                "seconds_per_epoch": round(spe, 3),
                "test_dice_pooled": row["test_dice_pooled"],
                "inner_val_dice": row["inner_val_dice"],
                "started_utc": row["started_utc"],
                "finished_utc": row["finished_utc"],
            })
            with args.out.open("w", newline="", encoding="utf-8") as fh:
                writer = csv.DictWriter(fh, fieldnames=COLUMNS)
                writer.writeheader()
                writer.writerows(rows)
            print(f"peak {row['host_peak_mb']} MB, {spe:.2f} s/epoch")

    print()
    print("=" * 78)
    print(f"  {'arm':<16}{'peak MB: median':>18}{'range':>18}"
          f"{'s/epoch: median':>18}{'range':>16}")
    print("-" * 78)
    for arm in arms:
        pk = [float(r["host_peak_mb"]) for r in rows if r["arm"] == arm]
        sp = [float(r["seconds_per_epoch"]) for r in rows if r["arm"] == arm]
        print(f"  {arm:<16}{statistics.median(pk):>18.1f}"
              f"{f'{min(pk):.1f} - {max(pk):.1f}':>18}"
              f"{statistics.median(sp):>18.2f}"
              f"{f'{min(sp):.2f} - {max(sp):.2f}':>16}")
    print("=" * 78)

    # Determinism: the same fit repeated must give the same number. If it does
    # not, the variation is not the host's and nothing here is interpretable.
    print()
    for arm in arms:
        dice = {r["test_dice_pooled"] for r in rows if r["arm"] == arm}
        epochs = {r["best_epoch"] for r in rows if r["arm"] == arm}
        ok = len(dice) == 1 and len(epochs) == 1
        print(f"  {'[PASS]' if ok else '[FAIL]'} {arm}: pooled Dice and selected "
              f"epoch identical across all {args.repeats} repeats"
              + ("" if ok else f" -- {len(dice)} distinct Dice, {len(epochs)} epochs"))

    print()
    print("  Report peak memory as the median with this range. The range is the")
    print("  instrument's own variation on an unchanged fit, so a difference")
    print("  between arms smaller than it cannot be attributed to the arms.")
    print(f"\n  {len(rows)} fit(s) in {(time.time() - started) / 3600:.2f} h -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
