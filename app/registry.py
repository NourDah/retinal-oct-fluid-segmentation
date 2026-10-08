"""Model registry: enumerate trained checkpoints and manage promotion.

On-disk layout:
    models/{model_name}/{version}/checkpoint.pt
    models/{model_name}/{version}/metadata.json
    models/{model_name}/PROMOTED          <- text file naming the live version

"Promotion" marks one version as the one served to clinicians, so
inference can request version="promoted" without knowing version numbers.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional

from app.config import MODELS_DIR

PROMOTED_MARKER = "PROMOTED"


def _version_sort_key(version: str) -> int:
    stripped = version.lstrip("v")
    return int(stripped) if stripped.isdigit() else 0


def list_model_names() -> List[str]:
    if not MODELS_DIR.exists():
        return []
    return sorted(p.name for p in MODELS_DIR.iterdir() if p.is_dir() and not p.name.startswith("."))


def list_versions(model_name: str) -> List[str]:
    model_dir = MODELS_DIR / model_name
    if not model_dir.is_dir():
        return []
    versions = [p.name for p in model_dir.iterdir() if p.is_dir() and (p / "checkpoint.pt").exists()]
    return sorted(versions, key=_version_sort_key)


def get_promoted_version(model_name: str) -> Optional[str]:
    marker = MODELS_DIR / model_name / PROMOTED_MARKER
    if not marker.exists():
        return None
    version = marker.read_text().strip()
    return version if version in list_versions(model_name) else None


def promote_version(model_name: str, version: str) -> None:
    """Mark `version` as the promoted (served) version for `model_name`."""
    if version not in list_versions(model_name):
        raise ValueError(f"Version '{version}' not found for model '{model_name}'")

    (MODELS_DIR / model_name / PROMOTED_MARKER).write_text(version)

    # Keep each version's metadata.json in sync so the flag travels with the checkpoint.
    for v in list_versions(model_name):
        meta_path = MODELS_DIR / model_name / v / "metadata.json"
        if not meta_path.exists():
            continue
        meta = json.loads(meta_path.read_text())
        meta["promoted"] = (v == version)
        meta_path.write_text(json.dumps(meta, indent=2))


def resolve_version(model_name: str, version: str) -> str:
    """Turn a symbolic version ("promoted" / "latest") into a concrete one."""
    versions = list_versions(model_name)
    if not versions:
        raise FileNotFoundError(f"No trained versions found for model '{model_name}'")

    if version == "promoted":
        promoted = get_promoted_version(model_name)
        if promoted:
            return promoted
        # Fall back to latest so inference still works before anything is promoted.
        return versions[-1]
    if version == "latest":
        return versions[-1]
    if version not in versions:
        raise FileNotFoundError(f"Version '{version}' not found for model '{model_name}'")
    return version


def get_version_info(model_name: str, version: str) -> dict:
    meta_path = MODELS_DIR / model_name / version / "metadata.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    checkpoint = MODELS_DIR / model_name / version / "checkpoint.pt"
    return {
        "version": version,
        "compute_mode": meta.get("compute_mode", "unknown"),
        "encoder_name": meta.get("encoder_name", "unknown"),
        "epoch": meta.get("epoch", 0),
        "val_dice": meta.get("val_dice"),
        "promoted": get_promoted_version(model_name) == version,
        "size_mb": round(checkpoint.stat().st_size / (1024 ** 2), 2) if checkpoint.exists() else 0.0,
    }


def model_status() -> Dict[str, dict]:
    """Full registry snapshot: {model_name: {versions: [...], promoted: version|null}}."""
    status: Dict[str, dict] = {}
    for name in list_model_names():
        versions = list_versions(name)
        if not versions:
            continue
        status[name] = {
            "versions": [get_version_info(name, v) for v in versions],
            "promoted": get_promoted_version(name),
        }
    return status
