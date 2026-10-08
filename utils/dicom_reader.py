"""DICOM series / single-file reading utilities, built on pydicom.

OCT volumes are commonly exported either as a DICOM series (one file per
B-scan in a directory) or a single multi-frame DICOM file. Both are
supported here and normalized to a single (D, H, W) float32 numpy array.
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

import numpy as np


def _sort_key(ds) -> float:
    # Prefer InstanceNumber, fall back to ImagePositionPatient[2] (z), else 0.
    if hasattr(ds, "InstanceNumber") and ds.InstanceNumber is not None:
        try:
            return float(ds.InstanceNumber)
        except (TypeError, ValueError):
            pass
    pos = getattr(ds, "ImagePositionPatient", None)
    if pos is not None and len(pos) == 3:
        try:
            return float(pos[2])
        except (TypeError, ValueError):
            pass
    return 0.0


def is_dicom_file(path: Path) -> bool:
    if path.suffix.lower() in (".dcm", ".dicom"):
        return True
    try:
        import pydicom
        pydicom.dcmread(str(path), stop_before_pixels=True)
        return True
    except Exception:
        return False


def read_dicom_series(directory: Path) -> Tuple[np.ndarray, dict]:
    """Read all DICOM files in `directory` as a sorted (D, H, W) volume.

    Returns (volume, metadata) where metadata includes pixel spacing / slice
    thickness when available.
    """
    import pydicom

    directory = Path(directory)
    files: List[Path] = sorted(p for p in directory.iterdir() if p.is_file())
    datasets = []
    for f in files:
        try:
            datasets.append(pydicom.dcmread(str(f)))
        except Exception:
            continue
    if not datasets:
        raise ValueError(f"No readable DICOM files found in {directory}")

    datasets.sort(key=_sort_key)
    slices = [ds.pixel_array.astype(np.float32) for ds in datasets]
    volume = np.stack(slices, axis=0)

    first = datasets[0]
    spacing = getattr(first, "PixelSpacing", [1.0, 1.0])
    thickness = float(getattr(first, "SliceThickness", 1.0))
    metadata = {
        "pixel_spacing": [float(s) for s in spacing],
        "slice_thickness": thickness,
        "num_slices": volume.shape[0],
        "patient_id": str(getattr(first, "PatientID", "")),
        "study_date": str(getattr(first, "StudyDate", "")),
    }
    return volume, metadata


def read_dicom_file(path: Path) -> Tuple[np.ndarray, dict]:
    """Read a single (possibly multi-frame) DICOM file as a (D, H, W) volume."""
    import pydicom

    ds = pydicom.dcmread(str(path))
    arr = ds.pixel_array.astype(np.float32)
    if arr.ndim == 2:
        volume = arr[np.newaxis, ...]
    elif arr.ndim == 3:
        volume = arr
    else:
        raise ValueError(f"Unexpected DICOM pixel array shape: {arr.shape}")

    spacing = getattr(ds, "PixelSpacing", [1.0, 1.0])
    metadata = {
        "pixel_spacing": [float(s) for s in spacing],
        "slice_thickness": float(getattr(ds, "SliceThickness", 1.0)),
        "num_slices": volume.shape[0],
        "patient_id": str(getattr(ds, "PatientID", "")),
        "study_date": str(getattr(ds, "StudyDate", "")),
    }
    return volume, metadata
