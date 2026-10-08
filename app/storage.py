"""Secure upload storage: accepts DICOM series, single DICOM files, image
stacks (PNG/JPG/TIFF), .npy volumes, or a .zip bundling any of the above.

Every upload is normalized into the same on-disk layout the training/
inference code expects:

    uploads/<volume_id>/raw/...          (original files, as uploaded)
    uploads/<volume_id>/images/slice_*.png  (normalized PNG slice stack)
    uploads/<volume_id>/metadata.json

`volume_id` is a UUID, never derived from user-supplied filenames, so path
traversal / filename collisions are not a concern.
"""
from __future__ import annotations

import json
import re
import shutil
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import List

from fastapi import UploadFile

from app.config import ALLOWED_UPLOAD_EXTENSIONS, MAX_UPLOAD_SIZE_BYTES, UPLOADS_DIR
from utils.stack_builder import load_volume_auto, normalize_volume
from utils.synthetic_data import save_volume_as_png_stack


_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def sanitize_filename(name: str) -> str:
    """Strip directory components and any character outside a safe allow-list."""
    name = Path(name).name  # drop any path components (path traversal guard)
    name = _SAFE_NAME_RE.sub("_", name)
    return name[:255] if name else "file"


def _validate_extension(filename: str) -> None:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        raise ValueError(f"Unsupported file type '{ext}'. Allowed: {sorted(ALLOWED_UPLOAD_EXTENSIONS)}")


async def _save_raw_files(files: List[UploadFile], raw_dir: Path) -> List[Path]:
    raw_dir.mkdir(parents=True, exist_ok=True)
    saved: List[Path] = []
    for f in files:
        safe_name = sanitize_filename(f.filename or "upload")
        _validate_extension(safe_name)

        dest = raw_dir / safe_name
        counter = 1
        while dest.exists():
            dest = raw_dir / f"{Path(safe_name).stem}_{counter}{Path(safe_name).suffix}"
            counter += 1

        size = 0
        with open(dest, "wb") as out:
            while chunk := await f.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_UPLOAD_SIZE_BYTES:
                    out.close()
                    dest.unlink(missing_ok=True)
                    raise ValueError(f"File '{safe_name}' exceeds max upload size "
                                      f"({MAX_UPLOAD_SIZE_BYTES // (1024**3)} GB)")
                out.write(chunk)
        saved.append(dest)
    return saved


def _maybe_extract_zip(raw_dir: Path, saved_files: List[Path]) -> Path:
    """If the upload was a single .zip, extract it (safely) and return the
    directory to load the volume from; otherwise return raw_dir unchanged.
    """
    zips = [p for p in saved_files if p.suffix.lower() == ".zip"]
    if not zips:
        return raw_dir

    extract_dir = raw_dir / "extracted"
    extract_dir.mkdir(exist_ok=True)
    for zpath in zips:
        with zipfile.ZipFile(zpath) as zf:
            for member in zf.infolist():
                member_path = Path(member.filename)
                if member_path.is_absolute() or ".." in member_path.parts:
                    raise ValueError(f"Unsafe path in zip archive: {member.filename}")
            zf.extractall(extract_dir)
    return extract_dir


async def save_upload(files: List[UploadFile], display_name: str | None = None) -> dict:
    """Save an uploaded volume (one or more files) and normalize it into a
    PNG slice stack ready for training/inference. Returns the volume metadata dict.
    """
    if not files:
        raise ValueError("No files provided")

    volume_id = str(uuid.uuid4())
    volume_dir = UPLOADS_DIR / volume_id
    raw_dir = volume_dir / "raw"

    saved_files = await _save_raw_files(files, raw_dir)
    load_source = _maybe_extract_zip(raw_dir, saved_files)

    # A single non-zip file loads directly; otherwise treat raw_dir as a directory series.
    if load_source is raw_dir and len(saved_files) == 1 and saved_files[0].suffix.lower() != ".zip":
        load_source = saved_files[0]

    volume, meta = load_volume_auto(load_source)
    volume = normalize_volume(volume)

    images_dir = volume_dir / "images"
    save_volume_as_png_stack(volume, images_dir)

    metadata = {
        "volume_id": volume_id,
        "display_name": display_name or volume_id,
        "num_slices": int(volume.shape[0]),
        "height": int(volume.shape[1]),
        "width": int(volume.shape[2]),
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
        "source_files": [p.name for p in saved_files],
        **{k: v for k, v in meta.items() if k not in ("source",)},
    }
    with open(volume_dir / "metadata.json", "w") as f:
        json.dump(metadata, f, indent=2)

    return metadata


def list_uploads() -> List[dict]:
    uploads = []
    if not UPLOADS_DIR.exists():
        return uploads
    for d in sorted(UPLOADS_DIR.iterdir(), reverse=True):
        if not d.is_dir() or d.name.startswith("_"):
            continue
        meta_path = d / "metadata.json"
        if meta_path.exists():
            uploads.append(json.loads(meta_path.read_text()))
    return uploads


def get_volume_dir(volume_id: str) -> Path:
    volume_dir = UPLOADS_DIR / volume_id
    if not volume_dir.is_dir():
        raise FileNotFoundError(f"Unknown volume_id: {volume_id}")
    return volume_dir


def delete_upload(volume_id: str) -> None:
    volume_dir = get_volume_dir(volume_id)
    shutil.rmtree(volume_dir)
