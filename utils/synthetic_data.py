"""Synthetic OCT-like volume + lesion-mask generator.

Produces plausible-looking B-scan volumes (banded retinal "layers" plus a
blob-shaped "lesion") purely from numpy, so the app has something to train
and run inference on without any real patient data. Not a clinical
simulator -- just enough structure (layered gradients, curvature, a
segmentable lesion) to exercise the full pipeline end-to-end.
"""
from __future__ import annotations

from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import Image


def _layered_bscan(height: int, width: int, rng: np.random.Generator) -> np.ndarray:
    """One synthetic B-scan: horizontal retinal layers with gentle curvature + speckle noise."""
    y = np.arange(height)[:, None]
    x = np.arange(width)[None, :]

    curvature = 15 * np.sin(x / width * np.pi) + rng.normal(0, 1.5, size=(1, width))
    num_layers = 5
    img = np.zeros((height, width), dtype=np.float32)
    layer_centers = np.linspace(height * 0.25, height * 0.75, num_layers)
    for i, center in enumerate(layer_centers):
        band = center + curvature
        intensity = 0.4 + 0.15 * (i % 2)
        sigma = height * 0.04
        img += intensity * np.exp(-0.5 * ((y - band) / sigma) ** 2)

    speckle = rng.normal(0, 0.05, size=(height, width))
    img = np.clip(img + speckle, 0, 1)
    return img.astype(np.float32)


# Depth bands (as a fraction of image height) where each compartment is
# placed, loosely mirroring where these findings actually sit: IRF within
# the retina, SRF beneath it, PED at the RPE/Bruch's interface below that.
# Purely so the synthetic classes are spatially distinguishable rather than
# three interchangeable blobs -- this is not an anatomical model.
_CLASS_BANDS = {
    1: (0.30, 0.50),   # IRF
    2: (0.50, 0.65),   # SRF
    3: (0.65, 0.80),   # PED
}


def _add_lesion(img: np.ndarray, rng: np.random.Generator,
                 class_idx: int = 1) -> Tuple[np.ndarray, np.ndarray]:
    """Overlay one blob-shaped lesion of the given class.

    Returns (image, label map) where the label map holds ``class_idx``
    inside the blob and 0 elsewhere.
    """
    height, width = img.shape
    lo, hi = _CLASS_BANDS.get(class_idx, (0.30, 0.70))
    cy = rng.integers(int(height * lo), max(int(height * hi), int(height * lo) + 1))
    cx = rng.integers(int(width * 0.2), int(width * 0.8))
    ry = rng.integers(int(height * 0.03), int(height * 0.08))
    rx = rng.integers(int(width * 0.03), int(width * 0.08))

    y, x = np.ogrid[:height, :width]
    blob = (((y - cy) / max(ry, 1)) ** 2 + ((x - cx) / max(rx, 1)) ** 2) <= 1.0

    lesion_img = img.copy()
    # Fluid is hypo-reflective on OCT; PED presents as an elevation. Give the
    # classes different intensity signatures so the task is learnable at all.
    delta = {1: -0.25, 2: -0.35, 3: 0.35}.get(class_idx, 0.35)
    lesion_img[blob] = np.clip(lesion_img[blob] + delta, 0, 1)

    labels = np.zeros((height, width), dtype=np.uint8)
    labels[blob] = class_idx
    return lesion_img, labels


def generate_synthetic_volume(depth: int = 32, height: int = 256, width: int = 256,
                               lesion_probability: float = 0.7,
                               num_classes: int = 4,
                               seed: int | None = None) -> Tuple[np.ndarray, np.ndarray]:
    """Generate one synthetic OCT volume + matching label volume.

    Returns (volume, labels): volume is float32 in [0, 1] shaped
    (depth, height, width); labels is uint8 holding class indices in
    ``0..num_classes-1`` with the same shape.

    Each volume is given a random subset of the foreground compartments,
    each spanning its own contiguous run of slices. That mirrors the way
    RETOUCH volumes rarely contain all three fluid types, which is what
    makes per-class metrics and the "absent class" handling in
    ``utils.metrics.per_class_dice`` worth testing.
    """
    rng = np.random.default_rng(seed)
    volume = np.zeros((depth, height, width), dtype=np.float32)
    labels = np.zeros((depth, height, width), dtype=np.uint8)

    foreground = list(range(1, max(num_classes, 2)))
    if num_classes == 1:
        foreground = [1]

    # Which compartments appear in this volume, and over which slices.
    spans = {}
    for c in foreground:
        if rng.random() >= lesion_probability:
            continue
        span = int(rng.integers(3, max(4, depth // 3)))
        start = int(rng.integers(0, max(1, depth - span)))
        spans[c] = set(range(start, min(depth, start + span)))

    for d in range(depth):
        bscan = _layered_bscan(height, width, rng)
        for c, slices in spans.items():
            if d in slices:
                bscan, slice_labels = _add_lesion(bscan, rng, class_idx=c)
                # Later compartments overwrite earlier ones where they
                # overlap; the label map stays single-valued per pixel.
                labels[d][slice_labels > 0] = c
        volume[d] = bscan

    return volume, labels


def save_volume_as_png_stack(volume: np.ndarray, out_dir: Path, prefix: str = "slice") -> None:
    """Write a [0, 1] intensity volume as 8-bit grayscale PNGs."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for i in range(volume.shape[0]):
        img = (np.clip(volume[i], 0, 1) * 255).astype(np.uint8)
        Image.fromarray(img).save(out_dir / f"{prefix}_{i:04d}.png")


def save_labels_as_png_stack(labels: np.ndarray, out_dir: Path, prefix: str = "slice") -> None:
    """Write a label volume as PNGs holding raw class indices.

    Deliberately NOT scaled to 0-255: the pixel value IS the class index, so
    masks round-trip through ``training.datasets.load_label_slice`` without
    any decoding ambiguity. The files look almost black in an image viewer --
    that is expected, and is the price of an unambiguous encoding.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for i in range(labels.shape[0]):
        Image.fromarray(labels[i].astype(np.uint8)).save(out_dir / f"{prefix}_{i:04d}.png")


def generate_demo_dataset(root: Path, num_volumes: int = 6, depth: int = 32,
                           height: int = 256, width: int = 256, num_classes: int = 4,
                           seed: int = 42) -> None:
    """Populate `root` with `num_volumes` synthetic volumes + label masks.

    Layout:
        root/images/volume_XXX/slice_0000.png ...
        root/masks/volume_XXX/slice_0000.png ...

    Mask PNGs hold raw class indices (0..num_classes-1), matching the
    encoding the datasets expect.
    """
    from training.labels import class_names

    root = Path(root)
    rng = np.random.default_rng(seed)
    names = class_names(num_classes)
    for i in range(num_volumes):
        vol_seed = int(rng.integers(0, 2**31 - 1))
        volume, labels = generate_synthetic_volume(
            depth=depth, height=height, width=width,
            num_classes=num_classes, seed=vol_seed,
        )
        vol_name = f"volume_{i:03d}"
        save_volume_as_png_stack(volume, root / "images" / vol_name)
        save_labels_as_png_stack(labels, root / "masks" / vol_name)

        present = [int(c) for c in np.unique(labels) if c != 0]
        label = ", ".join(names[c] for c in present) if present else "none"
        print(f"[synthetic_data] wrote {vol_name} ({depth} slices, compartments: {label})")
