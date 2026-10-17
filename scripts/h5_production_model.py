"""Train the one model H5 uses, on all ten Duke patients.

WHICH MODEL, AND WHY IT WAS NOT MINE TO CHOOSE
----------------------------------------------
Arm A -- 2D with a ResNet-18 encoder -- approved by the supervisor on
17 October 2026 on the grounds that it is the protocol's predesignated
baseline, so it is chosen for its role rather than for its score. Arm C
finished marginally ahead on per-patient Dice (0.6067 against 0.5927), and
that is precisely why selecting it now, with the arm results already visible,
would have been post-hoc model selection. Its advantage is inconclusive in any
case: the paired difference is +0.0140 with a confidence interval of
[-0.0146, +0.0468].

WHY A FIXED EPOCH COUNT, AND WHERE 24 COMES FROM
------------------------------------------------
The instruction is to train on all ten patients. That leaves no patient to
hold back, so there is no inner-validation set, so the frozen selection rule
-- highest inner-validation Dice -- has nothing to run on. The alternatives
were to hold a patient back (which contradicts the instruction), to stop on
training loss (which the protocol forbids), or to fix the epoch count in
advance. Only the third is admissible.

The count is the MEDIAN SELECTED EPOCH across Arm A's thirty cross-validation
fits: 24. It is an observed output of the frozen rule on this data rather than
a number chosen here, and it is read from the committed results file at run
time rather than typed in, so it cannot drift from the sweep it comes from.

Two notes on that choice. Each fold trained on eight patients and 88 annotated
slices; this model trains on ten and 110, so 24 epochs here delivers about a
quarter more gradient updates than 24 epochs did in a fold -- the count is, if
anything, slightly generous rather than short. And the median is used rather
than the mean (23.2) because the distribution is skewed by a handful of late
selections, up to epoch 42.

WHAT THIS SCRIPT DOES NOT DO
----------------------------
It does not touch the Noor cohort, read a label, or compute any outcome. It
trains a model and writes a checkpoint. Calibration is a separate script, run
afterwards, on the calibration half alone.

Usage:
    python scripts/h5_production_model.py
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import torch  # noqa: E402

from app import config as app_config  # noqa: E402
from training import protocol  # noqa: E402
from training.datasets import build_dataset  # noqa: E402
from training.losses import compute_class_weights  # noqa: E402
from training.splits import item_volume_ids  # noqa: E402
from training.train_loop import train_on_split  # noqa: E402
from utils.memory import MemoryTracker  # noqa: E402

ARM = ("2D", "resnet18")


def selected_epoch_median(csv_path: Path, arm: str) -> tuple[int, list[int]]:
    """The median selected epoch across that arm's fits, from the results file."""
    rows = [r for r in csv.DictReader(csv_path.open(newline="", encoding="utf-8"))
            if r["arm"] == arm]
    if not rows:
        raise SystemExit(f"No rows for arm {arm} in {csv_path}.")
    epochs = sorted(int(r["best_epoch"]) for r in rows)
    return int(statistics.median(epochs)), epochs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                  formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-root", type=Path, default=Path("data/duke_dme"))
    ap.add_argument("--sweep", type=Path, default=Path("results/crossval.csv"))
    ap.add_argument("--out", type=Path, default=Path("models/h5_production/v1"))
    ap.add_argument("--epochs", type=int, default=None,
                    help="Override the median-selected-epoch default. Recorded "
                         "as an override if used.")
    ap.add_argument("--seed", type=int, default=protocol.SEEDS[0])
    args = ap.parse_args()

    mode, encoder = ARM
    arm_label = f"{mode}:{encoder}"
    median_epoch, distribution = selected_epoch_median(args.sweep, arm_label)
    epochs = args.epochs or median_epoch

    device = torch.device(app_config.DEVICE)
    dataset = build_dataset(mode, args.data_root, img_size=protocol.IMG_SIZE,
                             k_slices=protocol.K_SLICES,
                             num_classes=protocol.NUM_CLASSES)
    patients = sorted(set(item_volume_ids(dataset)))

    print("=" * 76)
    print("  H5 PRODUCTION MODEL -- all ten Duke patients, no held-back patient")
    print("=" * 76)
    print(f"  arm        {arm_label}  (supervisor-approved baseline, 17 Oct 2026)")
    print(f"  {protocol.summary()}")
    print(f"  patients   {len(patients)}: {', '.join(patients)}")
    print(f"  items      {len(dataset)} annotated B-scans, all in training")
    print(f"  epochs     {epochs}"
          + ("" if args.epochs is None else "  (OVERRIDE -- not the frozen default)"))
    print(f"             median selected epoch across {len(distribution)} Arm A fits")
    print(f"             distribution {distribution[:6]} ... {distribution[-3:]}")
    print(f"  selection  none -- no inner-validation patient exists when all ten train")
    print()

    # Measured on the full training set, which here is every patient. The
    # protocol's "training subset only" rule is satisfied trivially: there is
    # no validation or test subset to exclude.
    weights = compute_class_weights(dataset, protocol.NUM_CLASSES, seed=args.seed)

    started = time.time()
    memory = MemoryTracker(device_type=device.type)
    memory.start()
    try:
        result = train_on_split(
            dataset, None, epochs=epochs, compute_mode=mode,
            encoder_name=encoder, k_slices=protocol.K_SLICES,
            img_size=protocol.IMG_SIZE, batch_size=protocol.BATCH_SIZE,
            accum_steps=protocol.ACCUM_STEPS,
            learning_rate=protocol.LEARNING_RATE,
            num_classes=protocol.NUM_CLASSES, device=device,
            pretrained=protocol.PRETRAINED, seed=args.seed, memory=memory,
            keep_best_state=True,
            on_epoch=lambda e, loss, d, pc, m: print(
                f"      epoch {e:>3}/{epochs}  loss {loss:.4f}", flush=True),
        )
    finally:
        memory.stop()
    seconds = time.time() - started

    # With no validation set the loop cannot select, so the final weights are
    # the model. train_on_split flags this as a degenerate selection, which is
    # correct and expected here rather than a fault.
    state = result["best_state"]
    if state is None:
        raise SystemExit(
            "No weights returned. train_on_split must be called with "
            "keep_best_state=True for this script to have anything to save."
        )

    args.out.mkdir(parents=True, exist_ok=True)
    torch.save(state, args.out / "checkpoint.pt")
    checkpoint_sha = hashlib.sha256(
        (args.out / "checkpoint.pt").read_bytes()).hexdigest()

    metadata = {
        "purpose": "H5 only: the segmentation model whose output the derived "
                    "finding is thresholded on. Not a cross-validation result "
                    "and not comparable with the arms.",
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "arm": arm_label, "compute_mode": mode, "encoder_name": encoder,
        "approved_by": "supervisor, 17 October 2026 -- Arm A as the "
                        "predesignated baseline, to avoid post-hoc model selection",
        "protocol": protocol.as_dict(),
        "epochs": epochs,
        "epoch_rule": ("median selected epoch across the arm's 30 "
                        "cross-validation fits; no inner-validation set exists "
                        "when all ten patients train, so the frozen selection "
                        "rule has nothing to run on and the count is fixed in "
                        "advance instead"),
        "epoch_distribution": distribution,
        "epochs_overridden": args.epochs is not None,
        "selection": "none -- final epoch kept; flagged degenerate by the "
                      "training loop, which is correct here",
        "selection_degenerate": result.get("selection_degenerate"),
        # The application's report reads this to state a volume's exposure. All
        # ten Duke patients are in training, so any Duke volume shown through
        # this model must be reported as seen in training.
        "training_groups": patients,
        "validation_groups": [],
        "n_items_train": len(dataset),
        "data_root": str(args.data_root),
        "seed": args.seed,
        "class_weights": [round(float(w), 4) for w in weights],
        "memory": result["memory"],
        "seconds": round(seconds, 1),
        "checkpoint_sha256": checkpoint_sha,
        "history": result["history"],
    }
    (args.out / "metadata.json").write_text(json.dumps(metadata, indent=2),
                                             encoding="utf-8")

    print()
    print(f"  trained in {seconds / 60:.1f} min, peak "
          f"{result['memory'].get('host_peak_mb')} MB")
    print(f"  wrote {args.out / 'checkpoint.pt'}")
    print(f"       sha256 {checkpoint_sha[:32]}...")
    print(f"  wrote {args.out / 'metadata.json'}")
    print()
    print("  All ten Duke patients are recorded as training groups, so the")
    print("  application will report any Duke volume shown through this model")
    print("  as seen in training. The Noor cohort is unseen by construction.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
