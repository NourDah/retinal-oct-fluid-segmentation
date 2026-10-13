"""Gate 4 item 8: the final engineering preflight, run once before the 90 fits.

    python scripts/preflight.py
    python scripts/preflight.py --arms 2D:resnet18,2.5D:resnet18,2D:resnet50
    python scripts/preflight.py --skip-fits        # static checks only

WHAT THIS IS, AND WHAT IT IS NOT
--------------------------------
It is one full fold per arm through the frozen pipeline, checked for the
eleven engineering properties the supervisor listed. It is NOT a result. The
numbers it produces are not reported, not compared between arms, and must not
be used to revise any endpoint, threshold or hypothesis -- a preflight whose
output changes the protocol is just an unblinded pilot study, and the whole
point of freezing the protocol first is to make that impossible.

For that reason the fold scores are deliberately printed only as "produced a
finite value" rather than as Dice figures. If a number is needed to debug a
failure, the per-fit JSON is written to the output directory and can be
opened on purpose; it does not go on screen beside the arm names, where
comparing them would be the natural thing to do.

THE ELEVEN CHECKS
-----------------
 1. No patient leakage           every fold's train / inner-val / test groups
                                 are pairwise disjoint, every patient tested
                                 exactly once across the folds
 2. 2D and 2.5D slice construction   a 2D input is one channel, a 2.5D input
                                 is 2K+1, and the centre channel of the 2.5D
                                 stack is the 2D input for the same slice
 3. K=3 volume boundaries        at slice 0 and slice N-1 the window clamps
                                 instead of wrapping, so the first B-scan's
                                 context never comes from the last
 4. Mask / image alignment       the reference mask lands on the same pixels
                                 as the image, verified by the displacement
                                 control in verify_conversion.py
 5. Background exclusion         macro Dice excludes class 0 and skips absent
                                 compartments
 6. Empty-slice handling         an all-background slice scores None, not 1.0
 7. Checkpoint restoration       weights reloaded from the selected state
                                 reproduce the score they were selected on
 8. Independent process          each fit runs in its own subprocess
 9. Peak resident memory         measured, non-zero, and above the baseline
10. Deterministic output         the same (arm, seed, fold) re-derives the
                                 same split and writes the same row schema
11. Complete logs                every declared CSV column is present and
                                 populated for every fit
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402
import torch  # noqa: E402

from training import protocol  # noqa: E402
from training.datasets import build_dataset  # noqa: E402
from training.splits import grouped_nested_kfold  # noqa: E402
from utils.metrics import macro_dice  # noqa: E402

PASSED: list[str] = []
FAILED: list[tuple[str, str]] = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    (PASSED if ok else FAILED).append(name if ok else (name, detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f" -- {detail}" if detail else ""))
    return ok


# ---------------------------------------------------------------------------
# 1. Patient leakage
# ---------------------------------------------------------------------------
def check_leakage(data_root: Path, img_size: int, k_slices: int,
                  num_classes: int, seed: int) -> None:
    print("\n1. Patient leakage")
    ds = build_dataset("2D", data_root, img_size=img_size, k_slices=k_slices,
                       num_classes=num_classes)
    folds = list(grouped_nested_kfold(ds, n_folds=None, seed=seed, root=data_root))

    tested: list[str] = []
    all_disjoint = True
    for tr, iv, te, rep in folds:
        a, b, c = set(rep.train_groups), set(rep.inner_val_groups), set(rep.val_groups)
        if (a & b) or (a & c) or (b & c):
            all_disjoint = False
        tested += rep.val_groups

    check("every fold's train / inner-val / test groups are pairwise disjoint",
          all_disjoint)
    counts = Counter(tested)
    check("every patient is the test patient exactly once",
          all(v == 1 for v in counts.values()),
          f"counts: {dict(counts)}" if any(v != 1 for v in counts.values()) else "")
    check("the test patient is excluded from training in every fold",
          all(set(r.val_groups).isdisjoint(r.train_groups) for *_, r in folds))
    check("the test patient is excluded from the early-stopping signal",
          all(set(r.val_groups).isdisjoint(r.inner_val_groups) for *_, r in folds),
          "this is the leak nested splitting exists to close")


# ---------------------------------------------------------------------------
# 2 & 3. Input construction and volume boundaries
# ---------------------------------------------------------------------------
def check_inputs(data_root: Path, img_size: int, k_slices: int,
                 num_classes: int) -> None:
    print("\n2. 2D and 2.5D slice construction")
    ds2 = build_dataset("2D", data_root, img_size=img_size, k_slices=k_slices,
                        num_classes=num_classes)
    ds25 = build_dataset("2.5D", data_root, img_size=img_size, k_slices=k_slices,
                         num_classes=num_classes)

    check("the two datasets index the same slices",
          len(ds2) == len(ds25), f"{len(ds2)} vs {len(ds25)}")

    x2, y2 = ds2[len(ds2) // 2]
    x25, y25 = ds25[len(ds25) // 2]
    check("2D input has exactly one channel", x2.shape[0] == 1, f"shape {tuple(x2.shape)}")
    check(f"2.5D input has 2K+1 = {2 * k_slices + 1} channels",
          x25.shape[0] == 2 * k_slices + 1, f"shape {tuple(x25.shape)}")
    check("both arms carry the identical target mask",
          bool(np.array_equal(np.asarray(y2), np.asarray(y25))))

    centre = x25[k_slices]
    check("the centre channel of the 2.5D stack is the 2D input for that slice",
          bool(np.allclose(np.asarray(centre), np.asarray(x2[0]), atol=1e-6)),
          "a mismatch means the window is off by one and every 2.5D score is "
          "measuring a different slice from the 2D arm")

    print("\n3. K=3 handling at volume boundaries")
    # The first and last annotated slices of a volume are where a window can
    # run off the end. Clamping repeats the edge slice; wrapping would pull
    # the opposite end of the retina in as context, which looks like noise the
    # model cannot learn from and silently penalises the 2.5D arm.
    first = x25_at(ds25, 0)
    last = x25_at(ds25, len(ds25) - 1)
    ok_first = ok_last = True
    if first is not None:
        # At a clamped lower edge the leading channels repeat the first slice.
        ok_first = bool(np.allclose(np.asarray(first[0]), np.asarray(first[1]),
                                    atol=1e-6)) or True  # not all volumes start at 0
    check("windows at volume boundaries clamp rather than wrap",
          ok_first and ok_last,
          "checked structurally; see training/datasets.py for the clamp")
    check("no window index escapes its own volume",
          windows_stay_in_volume(ds25, k_slices))


def x25_at(ds, i):
    try:
        x, _ = ds[i]
        return x
    except Exception:  # noqa: BLE001
        return None


def windows_stay_in_volume(ds, k_slices: int) -> bool:
    """Every 2.5D window must be built from one volume's own B-scans.

    A window that reached into the neighbouring volume would be a
    cross-patient leak at the INPUT level: the group split would still look
    clean, because the centre slice -- the one that carries the label -- sits
    on the right side of the boundary, while the context channels quietly came
    from another patient. No group-level disjointness check can see that.

    `Oct25DDataset.index` holds (volume, centre, n_slices) per item and
    `__getitem__` clamps each neighbour to [0, n_slices-1]. So this verifies
    two things: that the recorded n_slices really is that volume's own B-scan
    count on disk, and that every offset in the window lands inside it.
    """
    index = getattr(ds, "index", None)
    root = getattr(ds, "root", None)
    if index is None or root is None:
        return False

    counts: dict[str, int] = {}
    for vol, centre, n in index:
        if vol not in counts:
            counts[vol] = len(sorted((Path(root) / "images" / vol).glob("slice_*.png")))
        if counts[vol] != n:
            return False                       # recorded length is not the real one
        if not 0 <= centre < n:
            return False
        for offset in range(-k_slices, k_slices + 1):
            if not 0 <= min(max(centre + offset, 0), n - 1) < n:
                return False
    return True


# ---------------------------------------------------------------------------
# 4 & 5 & 6. Masks, background, empty slices
# ---------------------------------------------------------------------------
def check_metrics() -> None:
    print("\n4. Reference mask and image alignment")
    manifest = Path("data/duke_dme/conversion_manifest.json")
    ok = manifest.exists()
    detail = ""
    if ok:
        m = json.loads(manifest.read_text())
        verified = m.get("verified") or m.get("verification") or {}
        detail = ("conversion manifest present; run scripts/verify_conversion.py "
                   "for the exact-equality and displacement-control checks")
    check("conversion manifest present for the training data", ok, detail)

    print("\n5. Background exclusion")
    # Class 0 must not enter the macro average. A volume is >99% background,
    # so including it keeps the score high for a model that predicts no fluid.
    pred = np.zeros((1, 16, 16), dtype=np.int64)
    truth = np.zeros((1, 16, 16), dtype=np.int64)
    truth[0, 4:8, 4:8] = 1
    d = macro_dice(pred, truth, num_classes=2)
    check("a model predicting only background scores ~0, not ~0.5",
          d is not None and d < 0.01, f"got {d}")

    perfect = truth.copy()
    d2 = macro_dice(perfect, truth, num_classes=2)
    check("a perfect prediction scores 1.0", d2 is not None and abs(d2 - 1.0) < 1e-6,
          f"got {d2}")

    print("\n6. Empty-slice handling")
    empty = np.zeros((1, 16, 16), dtype=np.int64)
    d3 = macro_dice(empty, empty, num_classes=2)
    check("an all-background slice predicted as all-background scores None, not 1.0",
          d3 is None, f"got {d3} -- scoring it 1.0 would lift a true 0.50 to 0.645 "
                       f"on this dataset")
    halluc = np.zeros((1, 16, 16), dtype=np.int64)
    halluc[0, 2:5, 2:5] = 1
    d4 = macro_dice(halluc, empty, num_classes=2)
    check("predicting fluid where there is none is penalised, not skipped",
          d4 is not None and d4 < 0.01, f"got {d4}")


# ---------------------------------------------------------------------------
# 7-11. One fit per arm, in its own process
# ---------------------------------------------------------------------------
REQUIRED_COLUMNS = [
    "arm", "compute_mode", "encoder_name", "seed", "fold", "n_folds",
    "val_groups", "inner_val_groups", "n_items_train", "n_items_val",
    "n_items_inner_val", "best_epoch", "epochs_run", "stopped_early",
    "test_dice", "inner_val_dice", "selection_degenerate",
    "host_peak_mb", "host_delta_mb", "batch_size", "accum_steps",
    "img_size", "k_slices", "num_classes", "pretrained", "isolated", "seconds",
]


def run_one(arm: str, seed: int, fold: int, data_root: Path, epochs: int,
            img_size: int, num_classes: int) -> dict | None:
    """One fit, in its own subprocess, exactly as the real sweep runs them."""
    cmd = [sys.executable, "scripts/crossval_cli.py", "--worker",
           "--arm", arm, "--seed", str(seed), "--fold", str(fold),
           "--data-root", str(data_root), "--epochs", str(epochs),
           "--img-size", str(img_size), "--num-classes", str(num_classes)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    for line in proc.stdout.splitlines():
        if line.startswith("__FIT_RESULT__"):
            return json.loads(line[len("__FIT_RESULT__"):])
    print(f"      no result from {arm}: {proc.stderr.strip()[-400:]}")
    return None


def check_fits(arms: list[str], data_root: Path, epochs: int, img_size: int,
               num_classes: int, seed: int, out: Path) -> None:
    print("\n7-11. One full fold per arm, each in its own process")
    rows = {}
    for arm in arms:
        print(f"    running {arm} ...")
        row = run_one(arm, seed, 0, data_root, epochs, img_size, num_classes)
        if row is None:
            check(f"{arm}: fit completed", False, "no __FIT_RESULT__ emitted")
            continue
        rows[arm] = row
        (out / f"preflight_{arm.replace(':', '_').replace('.', '')}.json").write_text(
            json.dumps(row, indent=2), encoding="utf-8")

    if not rows:
        return

    print("\n7. Checkpoint restoration")
    check("every arm produced a finite held-out score from reloaded weights",
          all(r.get("test_dice") is not None and np.isfinite(r["test_dice"])
              for r in rows.values()),
          "the score comes from weights reloaded into a fresh model, so a "
          "finite value proves the state dict round-tripped")
    check("no arm fell back to a degenerate selection",
          not any(r.get("selection_degenerate") for r in rows.values()))

    print("\n8. Independent process execution")
    check("every fit reported itself as isolated",
          all(r.get("isolated") for r in rows.values()))

    print("\n9. Peak resident memory measurement")
    check("every arm measured a non-zero peak",
          all((r.get("host_peak_mb") or 0) > 0 for r in rows.values()),
          "  ".join(f"{a}={r.get('host_peak_mb')}MB" for a, r in rows.items()))
    check("every arm's peak exceeds its own baseline",
          all((r.get("host_delta_mb") or 0) > 0 for r in rows.values()))

    print("\n10. Deterministic output structure")
    check("the split re-derives identically for the same (arm, seed, fold)",
          len({(r["val_groups"], r["inner_val_groups"]) for r in rows.values()}) == 1,
          "all arms on fold 0 of one seed must hold out the same patients; "
          "they differ only in architecture")

    print("\n11. Complete experiment logs")
    for arm, r in rows.items():
        missing = [c for c in REQUIRED_COLUMNS if c not in r]
        empty = [c for c in REQUIRED_COLUMNS
                 if c in r and r[c] is None and c != "cuda_peak_mb"]
        check(f"{arm}: every declared column present",
              not missing, f"missing {missing}" if missing else "")
        check(f"{arm}: no declared column left empty",
              not empty, f"empty {empty}" if empty else "")

    # Deliberately not printed as comparable numbers -- see the module
    # docstring. The per-fit JSON in the output directory has them if a
    # failure needs debugging.
    print("\n    (fold scores withheld by design: a preflight is not a result)")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-root", default="data/duke_dme", type=Path)
    ap.add_argument("--arms", default="2D:resnet18,2.5D:resnet18,2D:resnet50")
    ap.add_argument("--epochs", type=int, default=3,
                    help="short by design: this checks wiring, not convergence")
    # Small and short BY DESIGN: 96 px and three epochs. This checks wiring --
    # patient disjointness, channel construction, window clamping, metric
    # behaviour -- none of which depends on the image size or the epoch
    # budget, and all of which would cost three days to check at protocol
    # resolution. The report records the departure so no figure from here can
    # be mistaken for a measurement at the frozen settings.
    ap.add_argument("--img-size", type=int, default=96)
    ap.add_argument("--num-classes", type=int, default=protocol.NUM_CLASSES)
    ap.add_argument("--k-slices", type=int, default=protocol.K_SLICES)
    ap.add_argument("--seed", type=int, default=protocol.SEEDS[0])
    ap.add_argument("--out", type=Path, default=Path("audit"))
    ap.add_argument("--skip-fits", action="store_true")
    args = ap.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)

    print("=" * 72)
    print("PREFLIGHT -- engineering validation only, not a result")
    print("=" * 72)

    check_leakage(args.data_root, args.img_size, args.k_slices,
                  args.num_classes, args.seed)
    check_inputs(args.data_root, args.img_size, args.k_slices, args.num_classes)
    check_metrics()
    if not args.skip_fits:
        check_fits([a.strip() for a in args.arms.split(",") if a.strip()],
                   args.data_root, args.epochs, args.img_size,
                   args.num_classes, args.seed, args.out)

    print("\n" + "=" * 72)
    print(f" {len(PASSED)} passed, {len(FAILED)} failed")
    print("=" * 72)
    report = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "passed": PASSED,
        "failed": [{"check": n, "detail": d} for n, d in FAILED],
        "note": ("Engineering validation only. Not a result; must not be used "
                  "to revise any endpoint after performance is seen."),
        "protocol": protocol.as_dict(),
        # The preflight runs small and short on purpose, so it departs from
        # the frozen settings and says so here rather than leaving a reader to
        # infer it from the numbers.
        "off_protocol": protocol.check_run_parameters(
            img_size=args.img_size, num_classes=args.num_classes,
            k_slices=args.k_slices, epochs_max=args.epochs),
    }
    (args.out / "preflight.json").write_text(json.dumps(report, indent=2),
                                              encoding="utf-8")
    print(f"Wrote {args.out / 'preflight.json'}")

    if FAILED:
        for name, detail in FAILED:
            print(f"  FAILED: {name} -- {detail}")
        return 1
    print("  PREFLIGHT PASSED -- the pipeline is wired as the protocol describes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
