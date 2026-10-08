"""Measure how optimistic a slice-level validation score is.

THE CORRECT COMPARISON
----------------------
An earlier version of this script trained two models -- one per split -- and
compared their validation scores. That is confounded: the two arms validate
on different slices, so any difference mixes the leakage effect with the
difficulty of whichever slices each arm happened to hold out.

This version trains ONE model and scores it on two evaluation sets:

  (a) leaky set  -- held-out slices from volumes the model DID train on
  (b) clean set  -- a volume the model never saw at all

The model, weights and epoch budget are identical for both. Only the
evaluation data differs, so the gap isolates what leakage buys: how much
better the model looks when graded on neighbours of its training slices
than on a genuinely unseen patient.

Gap > 0 means the slice-level number is optimistic. That gap is the amount
by which a leaky validation score would overstate real performance.

NOTE ON SYNTHETIC DATA
----------------------
Run on the synthetic demo set, this is expected to show little or no gap:
every synthetic volume comes from the same generator, so a held-out volume
is not meaningfully different from a training one and there is no
inter-patient variation for the leak to exploit. Leakage inflates results
because real patients differ. Treat a near-zero gap here as a property of
the synthetic data, not as evidence that leakage is harmless -- rerun on
real data to get a meaningful number.

Usage:
    python scripts/leakage_experiment.py --epochs 40 --mode 2D
    python scripts/leakage_experiment.py --epochs 40 --mode 2.5D --data-root data/retouch
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch  # noqa: E402
from torch.utils.data import DataLoader, Subset  # noqa: E402

from app import config as app_config  # noqa: E402
from training.datasets import build_dataset  # noqa: E402
from training.losses import build_loss  # noqa: E402
from training.model_factory import build_model  # noqa: E402
from training.splits import item_volume_ids  # noqa: E402
from utils.metrics import logits_to_labels, macro_dice  # noqa: E402


def evaluate(model, loader, device, num_classes) -> float:
    model.eval()
    scores = []
    with torch.no_grad():
        for images, targets in loader:
            logits = model(images.to(device))
            # macro_dice returns None for a batch with no foreground in either
            # the prediction or the target -- a correctly empty slice, which
            # says nothing about segmentation quality. Skip rather than score:
            # counting it as perfect would hand the model a free 1.0 on the
            # 32 of Duke's 110 annotated B-scans that contain no fluid.
            score = macro_dice(logits_to_labels(logits), targets.numpy(), num_classes)
            if score is not None:
                scores.append(score)
    return sum(scores) / max(len(scores), 1)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--epochs", type=int, default=40)
    parser.add_argument("--mode", default="2D", choices=["2D", "2.5D"])
    parser.add_argument("--encoder", default="resnet18")
    parser.add_argument("--num-classes", type=int, default=4)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--leaky-frac", type=float, default=0.2,
                        help="Fraction of training-volume slices held out as the leaky set")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--data-root", type=Path, default=app_config.SAMPLE_DATA_DIR)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()

    device = torch.device(app_config.DEVICE)
    dataset = build_dataset(args.mode, args.data_root, img_size=app_config.IMG_SIZE,
                             k_slices=app_config.K_SLICES, num_classes=args.num_classes)
    volumes = item_volume_ids(dataset)
    unique = sorted(set(volumes))
    if len(unique) < 2:
        raise SystemExit(f"Need at least 2 volumes to hold one out; found {len(unique)}.")

    rng = torch.Generator().manual_seed(args.seed)

    # One volume is quarantined entirely -- never trained on, never used for
    # model selection. It stands in for a genuinely new patient.
    held_out = unique[torch.randint(len(unique), (1,), generator=rng).item()]
    clean_idx = [i for i, v in enumerate(volumes) if v == held_out]
    pool_idx = [i for i, v in enumerate(volumes) if v != held_out]

    # From the remaining volumes, hold out a random sample of SLICES. These
    # come from volumes the model trains on -- this is the leaky set.
    perm = torch.randperm(len(pool_idx), generator=rng).tolist()
    n_leaky = max(1, int(len(pool_idx) * args.leaky_frac))
    leaky_idx = [pool_idx[i] for i in perm[:n_leaky]]
    train_idx = [pool_idx[i] for i in perm[n_leaky:]]

    train_ds = Subset(dataset, sorted(train_idx))
    leaky_ds = Subset(dataset, sorted(leaky_idx))
    clean_ds = Subset(dataset, sorted(clean_idx))

    train_volumes = sorted({volumes[i] for i in train_idx})
    leaky_volumes = sorted({volumes[i] for i in leaky_idx})

    print(f"Dataset      : {len(dataset)} items from {len(unique)} volumes, mode={args.mode}")
    print(f"Train        : {len(train_ds)} slices from {len(train_volumes)} volumes")
    print(f"Leaky eval   : {len(leaky_ds)} slices from {len(leaky_volumes)} volumes "
          f"-- ALL of which the model trains on")
    print(f"Clean eval   : {len(clean_ds)} slices from volume {held_out!r} "
          f"-- never seen in any form")
    print()

    torch.manual_seed(args.seed)
    model = build_model(args.mode, args.encoder, k_slices=app_config.K_SLICES,
                        num_classes=args.num_classes, pretrained=False).to(device)
    criterion = build_loss(args.num_classes).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)
    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True)
    leaky_loader = DataLoader(leaky_ds, batch_size=args.batch_size, shuffle=False)
    clean_loader = DataLoader(clean_ds, batch_size=args.batch_size, shuffle=False)

    history = []
    for epoch in range(1, args.epochs + 1):
        model.train()
        for images, targets in train_loader:
            optimizer.zero_grad(set_to_none=True)
            loss = criterion(model(images.to(device)), targets.to(device))
            loss.backward()
            optimizer.step()

        if epoch % 10 == 0 or epoch == args.epochs:
            leaky = evaluate(model, leaky_loader, device, args.num_classes)
            clean = evaluate(model, clean_loader, device, args.num_classes)
            history.append({"epoch": epoch, "leaky": round(leaky, 4),
                             "clean": round(clean, 4), "gap": round(leaky - clean, 4)})
            print(f"  epoch {epoch:>3}/{args.epochs}  leaky={leaky:.4f}  "
                  f"clean={clean:.4f}  gap={leaky - clean:+.4f}", flush=True)

    final = history[-1]
    gap = final["leaky"] - final["clean"]
    relative = (gap / final["clean"] * 100) if final["clean"] > 0 else float("nan")

    print("\n" + "=" * 66)
    print(f"  mode={args.mode}  epochs={args.epochs}  seed={args.seed}")
    print(f"  leaky eval  (slices from volumes it trained on) : {final['leaky']:.4f}")
    print(f"  clean eval  (a volume it never saw)             : {final['clean']:.4f}")
    print(f"  optimism of the leaky score                     : {gap:+.4f} ({relative:+.1f}%)")
    print("=" * 66)
    if gap > 0.02:
        print("\nThe leaky score overstates real performance by the gap above.")
    else:
        print("\nLittle or no gap. On synthetic data this is expected -- every volume")
        print("comes from the same generator, so a held-out volume is not meaningfully")
        print("different from a training one. It is NOT evidence that leakage is safe;")
        print("rerun on real data, where patients genuinely differ.")

    result = {
        "mode": args.mode, "epochs": args.epochs, "seed": args.seed,
        "data_root": str(args.data_root),
        "held_out_volume": held_out,
        "n_train_slices": len(train_ds),
        "n_leaky_slices": len(leaky_ds),
        "n_clean_slices": len(clean_ds),
        "leaky_dice": final["leaky"], "clean_dice": final["clean"],
        "optimism_absolute": round(gap, 4),
        "optimism_relative_pct": round(relative, 2),
        "history": history,
    }
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, indent=2))
        print(f"\nWrote {args.out}")


if __name__ == "__main__":
    main()
