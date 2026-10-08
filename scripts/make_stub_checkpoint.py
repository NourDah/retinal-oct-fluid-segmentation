"""Create a small untrained "stub" checkpoint so inference and the UI can be
exercised before any real training has run.

The weights are randomly initialized (no ImageNet download needed by
default), so its predictions are meaningless -- it exists purely to verify
the load -> predict -> overlay -> PDF report path works end to end.

Usage:
    python scripts/make_stub_checkpoint.py
    python scripts/make_stub_checkpoint.py --model-name oct_unet --mode 2D --encoder resnet18
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch  # noqa: E402

from app import config as app_config  # noqa: E402
from training.labels import class_names  # noqa: E402
from training.model_factory import build_model  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a stub checkpoint for testing inference/UI")
    parser.add_argument("--model-name", default="oct_unet")
    parser.add_argument("--version", default="v0")
    parser.add_argument("--mode", default=None, choices=["2D", "2.5D", "3D"],
                        help="Default: the auto-detected COMPUTE_MODE")
    parser.add_argument("--encoder", default=None, choices=["resnet18", "resnet50"],
                        help="Default: the auto-detected ENCODER_NAME")
    parser.add_argument("--pretrained", action="store_true",
                        help="Seed the encoder with ImageNet weights (downloads them)")
    parser.add_argument("--promote", action="store_true",
                        help="Mark this stub as the promoted version")
    parser.add_argument("--num-classes", type=int, default=None,
                        help="Head width (default: app config, 4 for RETOUCH)")
    args = parser.parse_args()

    compute_mode = args.mode or app_config.COMPUTE_MODE
    encoder_name = args.encoder or app_config.ENCODER_NAME
    num_classes = args.num_classes or app_config.NUM_CLASSES

    print(f"Building stub model: mode={compute_mode} encoder={encoder_name} "
          f"pretrained={args.pretrained}")
    model = build_model(compute_mode, encoder_name, k_slices=app_config.K_SLICES,
                        num_classes=num_classes, pretrained=args.pretrained)

    version_dir = app_config.MODELS_DIR / args.model_name / args.version
    version_dir.mkdir(parents=True, exist_ok=True)

    torch.save(model.state_dict(), version_dir / "checkpoint.pt")
    metadata = {
        "model_name": args.model_name,
        "version": args.version,
        "compute_mode": compute_mode,
        "encoder_name": encoder_name,
        "k_slices": app_config.K_SLICES,
        "img_size": app_config.IMG_SIZE,
        "num_classes": num_classes,
        "class_names": class_names(num_classes),
        "epoch": 0,
        "val_dice": None,
        "promoted": False,
        "stub": True,
        "note": "Randomly initialized stub checkpoint -- predictions are not meaningful.",
    }
    (version_dir / "metadata.json").write_text(json.dumps(metadata, indent=2))

    size_mb = (version_dir / "checkpoint.pt").stat().st_size / (1024 ** 2)
    print(f"Wrote {version_dir / 'checkpoint.pt'} ({size_mb:.1f} MB)")

    if args.promote:
        from app.registry import promote_version
        promote_version(args.model_name, args.version)
        print(f"Promoted {args.model_name}/{args.version}")

    print("\nTest it with:")
    print(f"  python scripts/predict_cli.py --volume volume_000 --model-name {args.model_name} "
          f"--version {args.version}")


if __name__ == "__main__":
    main()
