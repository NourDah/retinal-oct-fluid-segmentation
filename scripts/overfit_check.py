"""Stage 2 learnability check: can the pipeline fit the data at all?

WHAT THIS DOES AND DOES NOT TEST
--------------------------------
It tests that the training pipeline is wired correctly end to end -- dataset,
loss, optimiser, head width, class weights -- by confirming that a model can
drive the loss down and reach a high Dice on a handful of slices. A failure
here means something in that chain is broken.

It does NOT test image-mask alignment, and must never be presented as if it
did. A 14M-parameter U-Net can memorise an arbitrary image-to-mask mapping
whether or not the mask sits over the fluid. Measured on this dataset,
deliberately shifted masks reached 0.819 Dice against 0.883 for the correct
pairing -- nowhere near enough separation to diagnose anything. The shifted
arm is retained below as a *capacity reference*, to make that point concrete,
not as a control that can pass or fail.

Alignment and conversion fidelity are tested by `scripts/verify_conversion.py`,
which compares every written PNG against the source .mat arrays and checks
that masks sit over hypo-reflective tissue. That is the Stage 2 gate.

This is a diagnostic, not an experiment. It trains on its data and scores on
the same data; that is deliberate. No checkpoint is written and nothing here
belongs in a results table.

USAGE
-----
    python scripts/overfit_check.py --data-root data/duke_dme
    python scripts/overfit_check.py --data-root data/duke_dme --slices 12 --epochs 120
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402
import torch  # noqa: E402
from torch.utils.data import DataLoader, Subset  # noqa: E402

from app import config as app_config  # noqa: E402
from training.datasets import build_dataset  # noqa: E402
from training.losses import build_loss, compute_class_weights  # noqa: E402
from training.model_factory import build_model  # noqa: E402
from utils.metrics import per_class_dice  # noqa: E402

PASS_DICE = 0.85


class ShiftedTargets(torch.utils.data.Dataset):
    """Wraps a dataset and rolls every target, breaking image-mask alignment.

    A capacity reference, not a control: it shows how well the model scores on
    data it cannot possibly have learned legitimately, which is why a high
    score on the real pairing says nothing about alignment.
    """

    def __init__(self, base, shift: int = 60):
        self.base = base
        self.shift = shift

    def __len__(self):
        return len(self.base)

    def __getitem__(self, idx):
        image, target = self.base[idx]
        return image, torch.roll(target, shifts=self.shift, dims=-1)


def overfit(dataset, *, label: str, epochs: int, img_size: int, num_classes: int,
             device: torch.device, lr: float, class_weights) -> dict:
    torch.manual_seed(0)
    loader = DataLoader(dataset, batch_size=2, shuffle=True, num_workers=0)
    model = build_model("2D", "resnet18", num_classes=num_classes, pretrained=True).to(device)
    criterion = build_loss(num_classes, class_weights=class_weights).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)

    model.train()
    for epoch in range(1, epochs + 1):
        total = 0.0
        for images, targets in loader:
            images, targets = images.to(device), targets.to(device)
            optimizer.zero_grad(set_to_none=True)
            loss = criterion(model(images), targets)
            loss.backward()
            optimizer.step()
            total += loss.item()
        if epoch % max(epochs // 6, 1) == 0 or epoch == 1:
            print(f"    [{label}] epoch {epoch:>4}/{epochs}  loss {total/max(len(loader),1):.4f}")

    # Score on the training data on purpose: this measures memorisation.
    model.eval()
    sums, counts = {}, {}
    with torch.no_grad():
        for images, targets in DataLoader(dataset, batch_size=2, num_workers=0):
            logits = model(images.to(device))
            preds = logits.argmax(dim=1).cpu().numpy()
            for c, value in per_class_dice(preds, targets.numpy(), num_classes).items():
                if value is not None:
                    sums[c] = sums.get(c, 0.0) + value
                    counts[c] = counts.get(c, 0) + 1
    return {c: round(sums[c] / counts[c], 4) for c in sorted(sums)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                      formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-root", type=Path, default=Path("data/duke_dme"))
    parser.add_argument("--slices", type=int, default=8,
                        help="How many annotated slices to memorise.")
    parser.add_argument("--epochs", type=int, default=80)
    parser.add_argument("--img-size", type=int, default=256)
    parser.add_argument("--lr", type=float, default=1e-3,
                        help="Higher than training: the goal is fast memorisation.")
    parser.add_argument("--num-classes", type=int, default=2)
    parser.add_argument("--shift", type=int, default=60,
                        help="Lateral mask shift, in pixels, for the control.")
    parser.add_argument("--skip-control", action="store_true")
    args = parser.parse_args()

    device = torch.device(app_config.DEVICE)
    full = build_dataset("2D", args.data_root, img_size=args.img_size,
                          num_classes=args.num_classes)
    if len(full) == 0:
        raise SystemExit(f"No annotated slices under {args.data_root}.")

    # Prefer slices that actually contain fluid -- memorising all-background
    # masks proves nothing about alignment.
    with_fluid = []
    for i in range(len(full)):
        _, target = full[i]
        if int((target > 0).sum()) > 0:
            with_fluid.append(i)
        if len(with_fluid) >= args.slices:
            break
    if len(with_fluid) < 2:
        raise SystemExit("Fewer than two slices contain fluid; cannot run the check.")

    tiny = Subset(full, with_fluid)
    weights = compute_class_weights(tiny, args.num_classes)

    print("=" * 68)
    print(" STAGE 2 -- pipeline learnability (NOT an alignment test)")
    print("=" * 68)
    print(f"  slices        : {len(tiny)} (with fluid), from {args.data_root}")
    print(f"  img_size      : {args.img_size}   num_classes: {args.num_classes}")
    print(f"  device        : {device.type}   epochs: {args.epochs}   lr: {args.lr}")
    print(f"  class weights : {[round(w,3) for w in weights.tolist()]}")
    print()

    print("  Training on the REAL pairing ...")
    real = overfit(tiny, label="real", epochs=args.epochs, img_size=args.img_size,
                    num_classes=args.num_classes, device=device, lr=args.lr,
                    class_weights=weights)
    real_fg = real.get(1)
    print(f"  -> train Dice per class: {real}")
    print()

    control_fg = None
    if not args.skip_control:
        print(f"  Training on SHIFTED masks (+{args.shift}px) -- capacity reference ...")
        control = overfit(ShiftedTargets(tiny, args.shift), label="shifted",
                           epochs=args.epochs, img_size=args.img_size,
                           num_classes=args.num_classes, device=device, lr=args.lr,
                           class_weights=weights)
        control_fg = control.get(1)
        print(f"  -> train Dice per class: {control}")
        print()

    print("-" * 68)
    print(f"  real pairing   foreground Dice : {real_fg}")
    if control_fg is not None:
        print(f"  shifted masks  foreground Dice : {control_fg}")
    print("-" * 68)

    if real_fg is None or real_fg < PASS_DICE:
        print(f"  FAIL: the pipeline could not fit {len(tiny)} slices "
              f"(Dice {real_fg} < {PASS_DICE}).")
        print("  Something in the training chain is broken. Check the head width,")
        print("  the loss and its class weights, the learning rate, and that")
        print("  load_label_slice decodes mask values as class indices.")
        raise SystemExit(1)

    print(f"  PASS: the pipeline fits the data (Dice {real_fg}).")
    if control_fg is not None:
        print(f"  Shifted masks reached {control_fg} -- close behind, which is why")
        print("  this cannot be read as evidence of alignment. Run")
        print("  scripts/verify_conversion.py for that.")


if __name__ == "__main__":
    main()
