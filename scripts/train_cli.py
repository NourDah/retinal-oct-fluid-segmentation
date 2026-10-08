"""Command-line training entry point (no web server required).

Usage:
    python scripts/train_cli.py --epochs 5
    python scripts/train_cli.py --epochs 20 --mode 2.5D --encoder resnet50 --batch-size 4

Compute mode and encoder default to the auto-detected values; see the
env-var overrides documented in app/config.py.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import config as app_config  # noqa: E402
from training.jobs import job_registry  # noqa: E402
from training.train_loop import train_model  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Train an OCT segmentation model")
    parser.add_argument("--model-name", default="oct_unet")
    parser.add_argument("--data-root", type=Path, default=app_config.SAMPLE_DATA_DIR,
                        help="Dataset root containing images/ and masks/ (default: sample_data/)")
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--mode", default=None, choices=["2D", "2.5D", "3D"])
    parser.add_argument("--encoder", default=None, choices=["resnet18", "resnet50"])
    parser.add_argument("--batch-size", type=int, default=None)
    parser.add_argument("--accum-steps", type=int, default=None)
    parser.add_argument("--lr", type=float, default=None)
    parser.add_argument("--seed", type=int, default=42,
                        help="Split/shuffle seed; recorded in checkpoint metadata")
    parser.add_argument("--num-classes", type=int, default=None,
                        help="Head width (default: app config, 4 for RETOUCH)")
    parser.add_argument("--no-pretrained", action="store_true",
                        help="Skip the ImageNet weight download (random init)")
    args = parser.parse_args()

    job = job_registry.create(
        compute_mode=args.mode or app_config.COMPUTE_MODE,
        encoder_name=args.encoder or app_config.ENCODER_NAME,
        model_name=args.model_name,
        total_epochs=args.epochs,
    )

    train_model(
        job_id=job.job_id,
        model_name=args.model_name,
        data_root=args.data_root,
        epochs=args.epochs,
        compute_mode=args.mode,
        encoder_name=args.encoder,
        batch_size=args.batch_size,
        accum_steps=args.accum_steps,
        learning_rate=args.lr,
        num_classes=args.num_classes,
        seed=args.seed,
        pretrained=not args.no_pretrained,
    )

    final = job_registry.get(job.job_id)
    print(f"\nJob {final.job_id}: {final.status}")
    print(f"Checkpoint: models/{final.model_name}/{final.version}/checkpoint.pt")
    print(f"\nPromote it with:\n  python -c \"from app.registry import promote_version; "
          f"promote_version('{final.model_name}', '{final.version}')\"")


if __name__ == "__main__":
    main()
