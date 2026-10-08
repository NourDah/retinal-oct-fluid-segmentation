"""Build a (D, H, W) volume from a stack of ordinary image files (PNG/JPG/TIFF)
or load one directly from a .npy file. Used for non-DICOM OCT exports.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import List, Tuple

import numpy as np
from PIL import Image

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tif", ".tiff"}


def _natural_sort_key(path: Path):
    parts = re.split(r"(\d+)", path.stem)
    return [int(p) if p.isdigit() else p.lower() for p in parts]


def build_stack_from_images(paths: List[Path]) -> np.ndarray:
    """Stack a list of 2D grayscale images (sorted naturally by filename) into (D, H, W)."""
    sorted_paths = sorted(paths, key=_natural_sort_key)
    slices = []
    for p in sorted_paths:
        img = Image.open(p).convert("L")
        slices.append(np.asarray(img, dtype=np.float32))
    if not slices:
        raise ValueError("No images provided to build_stack_from_images")
    shapes = {s.shape for s in slices}
    if len(shapes) > 1:
        target = slices[0].shape
        slices = [np.asarray(Image.fromarray(s).resize((target[1], target[0])), dtype=np.float32) for s in slices]
    return np.stack(slices, axis=0)


def build_stack_from_directory(directory: Path) -> np.ndarray:
    directory = Path(directory)
    paths = [p for p in directory.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS]
    return build_stack_from_images(paths)


def load_npy_volume(path: Path) -> np.ndarray:
    volume = np.load(str(path)).astype(np.float32)
    if volume.ndim == 2:
        volume = volume[np.newaxis, ...]
    return volume


def normalize_volume(volume: np.ndarray) -> np.ndarray:
    """Scale a volume to [0, 1] using its own min/max (robust to arbitrary bit depth)."""
    vmin, vmax = float(volume.min()), float(volume.max())
    if vmax - vmin < 1e-8:
        return np.zeros_like(volume, dtype=np.float32)
    return ((volume - vmin) / (vmax - vmin)).astype(np.float32)


def load_volume_auto(path: Path) -> Tuple[np.ndarray, dict]:
    """Load a volume from a path that may be: a directory of DICOM files, a
    directory of images, a single multi-frame DICOM, or a .npy file.
    """
    from utils.dicom_reader import is_dicom_file, read_dicom_file, read_dicom_series

    path = Path(path)
    metadata = {"source": str(path)}

    if path.is_dir():
        dicom_files = [p for p in path.iterdir() if p.is_file() and is_dicom_file(p)]
        if dicom_files:
            volume, meta = read_dicom_series(path)
            metadata.update(meta)
            return volume, metadata
        volume = build_stack_from_directory(path)
        metadata["num_slices"] = volume.shape[0]
        return volume, metadata

    if path.suffix.lower() == ".npy":
        volume = load_npy_volume(path)
        metadata["num_slices"] = volume.shape[0]
        return volume, metadata

    if path.suffix.lower() in (".dcm", ".dicom") or is_dicom_file(path):
        volume, meta = read_dicom_file(path)
        metadata.update(meta)
        return volume, metadata

    if path.suffix.lower() in IMAGE_EXTENSIONS:
        volume = build_stack_from_images([path])
        metadata["num_slices"] = 1
        return volume, metadata

    raise ValueError(f"Unrecognized volume format: {path}")
