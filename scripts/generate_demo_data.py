"""Generate the synthetic demo dataset into sample_data/.

Usage:
    python scripts/generate_demo_data.py
    python scripts/generate_demo_data.py --num-volumes 10 --depth 48 --size 256
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import SAMPLE_DATA_DIR  # noqa: E402
from utils.synthetic_data import generate_demo_dataset  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic OCT demo data")
    parser.add_argument("--out", type=Path, default=SAMPLE_DATA_DIR,
                        help="Output root (default: sample_data/)")
    parser.add_argument("--num-volumes", type=int, default=6)
    parser.add_argument("--depth", type=int, default=32, help="Slices per volume")
    parser.add_argument("--size", type=int, default=256, help="Slice height/width in pixels")
    parser.add_argument("--num-classes", type=int, default=4,
                        help="Label scheme width (default 4: background/IRF/SRF/PED)")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    print(f"Generating {args.num_volumes} synthetic volumes into {args.out} ...")
    generate_demo_dataset(
        root=args.out,
        num_volumes=args.num_volumes,
        depth=args.depth,
        height=args.size,
        width=args.size,
        num_classes=args.num_classes,
        seed=args.seed,
    )
    print(f"\nDone. Dataset layout:\n  {args.out}/images/volume_XXX/slice_XXXX.png"
          f"\n  {args.out}/masks/volume_XXX/slice_XXXX.png")


if __name__ == "__main__":
    main()
