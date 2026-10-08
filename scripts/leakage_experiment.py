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
    python scripts/leakage_experiment.py --all-volumes --out results/leakage_2D.json
    python scripts/leakage_experiment.py --all-volumes --mode 2.5D --out results/leakage_25D.json

Defaults match the frozen Phase 1 training configuration (Duke, 2-class head,
lr 1e-3, 256 px, ImageNet init), so a bare invocation measures the optimism of
the setup actually in use rather than of some other one.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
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


def run_one(dataset, volumes, unique, held_out: str, args, device) -> dict:
    """Train one model and score it on the leaky and the clean set.

    `held_out` is quarantined entirely -- never trained on, never used for
    model selection, and in fact there IS no model selection here: the model
    is trained for a fixed epoch budget and both sets are scored from the same
    final weights. That is deliberate. The question is what the evaluation set
    buys, so nothing else may differ between the two scores.
    """
    rng = torch.Generator().manual_seed(args.seed)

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

    torch.manual_seed(args.seed)
    model = build_model(args.mode, args.encoder, k_slices=app_config.K_SLICES,
                        num_classes=args.num_classes,
                        pretrained=args.pretrained).to(device)
    criterion = build_loss(args.num_classes).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)
    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True)
    leaky_loader = DataLoader(leaky_ds, batch_size=args.batch_size, shuffle=False)
    clean_loader = DataLoader(clean_ds, batch_size=args.batch_size, shuffle=False)

    started = time.time()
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
            print(f"    epoch {epoch:>3}/{args.epochs}  leaky={leaky:.4f}  "
                  f"clean={clean:.4f}  gap={leaky - clean:+.4f}", flush=True)

    final = history[-1]
    gap = final["leaky"] - final["clean"]
    return {
        "held_out_volume": held_out,
        "n_train_slices": len(train_ds),
        "n_leaky_slices": len(leaky_ds),
        "n_clean_slices": len(clean_ds),
        "leaky_dice": final["leaky"],
        "clean_dice": final["clean"],
        "optimism_absolute": round(gap, 4),
        "optimism_relative_pct": round(gap / final["clean"] * 100, 2)
        if final["clean"] > 0 else None,
        "seconds": round(time.time() - started, 1),
        "history": history,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--epochs", type=int, default=40)
    parser.add_argument("--mode", default="2D", choices=["2D", "2.5D"])
    parser.add_argument("--encoder", default="resnet18")
    # Defaults below match the frozen Phase 1 training configuration, so a bare
    # invocation measures the optimism of the setup actually in use. They used
    # to default to the synthetic demo set with a 4-class head, a 1e-4 learning
    # rate and randomly initialised weights -- none of which the experiments
    # use, which would have made the measured gap a property of a
    # configuration that appears nowhere in the thesis.
    parser.add_argument("--num-classes", type=int, default=2,
                        help="Duke is background + IRF")
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--img-size", type=int, default=256)
    parser.add_argument("--pretrained", action=argparse.BooleanOptionalAction,
                        default=True, help="ImageNet init, as the frozen arms use")
    parser.add_argument("--leaky-frac", type=float, default=0.2,
                        help="Fraction of training-volume slices held out as the leaky set")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--data-root", type=Path, default=Path("data/duke_dme"))
    parser.add_argument("--all-volumes", action="store_true",
                        help="Repeat with every volume held out in turn (recommended)")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()

    device = torch.device(app_config.DEVICE)
    dataset = build_dataset(args.mode, args.data_root, img_size=args.img_size,
                             k_slices=app_config.K_SLICES, num_classes=args.num_classes)
    volumes = item_volume_ids(dataset)
    unique = sorted(set(volumes))
    if len(unique) < 2:
        raise SystemExit(f"Need at least 2 volumes to hold one out; found {len(unique)}.")

    # Every volume held out in turn, not one drawn at random.
    #
    # A single draw gives a point estimate with no uncertainty attached, and on
    # this cohort that is not good enough: lesion burden varies twenty-fold
    # across the ten Duke patients, from 0.104% of annotated pixels to 2.123%.
    # Which patient happens to be quarantined therefore moves the measured gap
    # a great deal, and a single number would be reporting that draw as though
    # it were the effect. Holding each out in turn gives ten paired
    # observations -- the same unit of analysis the main experiment uses -- so
    # the gap can be reported with a spread rather than asserted.
    targets = unique if args.all_volumes else [
        unique[torch.randint(len(unique), (1,),
                             generator=torch.Generator().manual_seed(args.seed)).item()]
    ]

    print(f"Dataset   : {len(dataset)} items from {len(unique)} volumes, mode={args.mode}")
    print(f"Config    : {args.epochs} epochs, lr={args.lr}, img={args.img_size}, "
          f"classes={args.num_classes}, pretrained={args.pretrained}")
    print(f"Holding out: {len(targets)} volume(s)\n")

    runs = []
    for n, held_out in enumerate(targets, 1):
        print(f"[{n}/{len(targets)}] held out: {held_out}")
        runs.append(run_one(dataset, volumes, unique, held_out, args, device))
        r = runs[-1]
        print(f"    -> leaky {r['leaky_dice']:.4f}  clean {r['clean_dice']:.4f}  "
              f"optimism {r['optimism_absolute']:+.4f}  ({r['seconds']:.0f}s)\n",
              flush=True)
        if args.out:                      # checkpoint after every run
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps({"config": vars(args) | {
                "data_root": str(args.data_root), "out": str(args.out)},
                "runs": runs}, indent=2, default=str))

    gaps = [r["optimism_absolute"] for r in runs]
    leaky = [r["leaky_dice"] for r in runs]
    clean = [r["clean_dice"] for r in runs]

    print("=" * 70)
    print(f"  SLICE-LEAKAGE OPTIMISM  --  mode={args.mode}, {len(runs)} held-out volume(s)")
    print("=" * 70)
    print(f"  {'held out':<14} {'leaky':>8} {'clean':>8} {'optimism':>10}")
    for r in runs:
        print(f"  {r['held_out_volume']:<14} {r['leaky_dice']:>8.4f} "
              f"{r['clean_dice']:>8.4f} {r['optimism_absolute']:>+10.4f}")
    print("-" * 70)
    if len(runs) > 1:
        print(f"  {'mean':<14} {statistics.mean(leaky):>8.4f} "
              f"{statistics.mean(clean):>8.4f} {statistics.mean(gaps):>+10.4f}")
        print(f"  {'median':<14} {statistics.median(leaky):>8.4f} "
              f"{statistics.median(clean):>8.4f} {statistics.median(gaps):>+10.4f}")
        print(f"  {'min / max':<14} {'':>8} {'':>8} "
              f"{min(gaps):>+.4f} / {max(gaps):>+.4f}")
        if len(runs) > 2:
            print(f"  {'sd':<14} {'':>8} {'':>8} {statistics.stdev(gaps):>10.4f}")
    print("=" * 70)

    mean_gap = statistics.mean(gaps)
    positive = sum(1 for g in gaps if g > 0)
    print(f"\n  The leaky score was optimistic in {positive} of {len(gaps)} cases.")
    print(f"  Mean optimism: {mean_gap:+.4f} Dice.")
    print("\n  This is the amount by which a slice-level validation score would")
    print("  overstate performance on a genuinely new patient. It is the reason")
    print("  the main experiment splits by patient and not by slice.")
    if args.data_root.name not in ("duke_dme", "retouch"):
        print("\n  NOTE: not run on real patient data. On synthetic volumes every")
        print("  volume comes from one generator, so a held-out volume is not")
        print("  meaningfully different from a training one and the gap collapses.")
        print("  A small gap here is a property of the data, not evidence that")
        print("  leakage is harmless.")

    if args.out:
        summary = {
            "n_runs": len(runs),
            "mean_optimism": round(mean_gap, 4),
            "median_optimism": round(statistics.median(gaps), 4),
            "min_optimism": round(min(gaps), 4),
            "max_optimism": round(max(gaps), 4),
            "sd_optimism": round(statistics.stdev(gaps), 4) if len(gaps) > 2 else None,
            "mean_leaky_dice": round(statistics.mean(leaky), 4),
            "mean_clean_dice": round(statistics.mean(clean), 4),
            "n_positive_gaps": positive,
        }
        args.out.write_text(json.dumps({
            "config": vars(args) | {"data_root": str(args.data_root),
                                     "out": str(args.out)},
            "summary": summary,
            "runs": runs,
        }, indent=2, default=str))
        print(f"\nWrote {args.out}")


if __name__ == "__main__":
    main()
