"""Inference pipeline: load a checkpoint, run slice/volume prediction,
postprocess, aggregate per-volume area/volume, and produce overlay images.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import numpy as np
import torch
from PIL import Image

from app import config as app_config
from training.amp_compat import autocast
from training.datasets import load_gray_slice
from training.assessment import Thresholds, assess_volume
from training.calibration import resolve_rule
from training.labels import class_color, class_names, foreground_indices
from training.model_factory import build_model


class LoadedModel:
    def __init__(self, model: torch.nn.Module, metadata: dict, device: torch.device):
        self.model = model
        self.metadata = metadata
        self.device = device


def load_checkpoint(model_name: str, version: str = "promoted") -> LoadedModel:
    """Load a trained model. `version` may be a concrete version ("v2"), or
    the symbolic "promoted" / "latest" (resolved via app.registry).
    """
    from app.registry import resolve_version

    version = resolve_version(model_name, version)
    version_dir = app_config.MODELS_DIR / model_name / version
    metadata_path = version_dir / "metadata.json"
    checkpoint_path = version_dir / "checkpoint.pt"
    if not metadata_path.exists() or not checkpoint_path.exists():
        raise FileNotFoundError(f"Missing checkpoint/metadata for {model_name}/{version}")

    metadata = json.loads(metadata_path.read_text())
    # Ensure identity fields are present even for hand-made/stub checkpoints.
    metadata.setdefault("model_name", model_name)
    metadata["version"] = version
    # Checkpoints written before the multiclass migration have no
    # "num_classes" key and are binary. Defaulting to 1 here is what keeps
    # them loadable -- the architecture must match the saved weights, so the
    # head width always comes from the checkpoint, never from app_config.
    metadata.setdefault("num_classes", 1)
    metadata.setdefault("class_names", class_names(metadata["num_classes"]))
    device = torch.device(app_config.DEVICE)

    model = build_model(
        metadata["compute_mode"], metadata["encoder_name"],
        k_slices=metadata.get("k_slices", app_config.K_SLICES),
        num_classes=metadata["num_classes"], pretrained=False,
    )
    state_dict = torch.load(str(checkpoint_path), map_location=device)
    model.load_state_dict(state_dict)
    model.to(device)
    model.eval()

    return LoadedModel(model=model, metadata=metadata, device=device)


def _build_input(loaded: LoadedModel, slice_paths: list[Path], center_idx: int) -> np.ndarray:
    """Assemble the network input for one slice, matching the checkpoint's mode."""
    img_size = loaded.metadata.get("img_size", app_config.IMG_SIZE)
    compute_mode = loaded.metadata["compute_mode"]

    if compute_mode == "2.5D":
        k = loaded.metadata.get("k_slices", app_config.K_SLICES)
        n = len(slice_paths)
        channels = []
        for offset in range(-k, k + 1):
            idx = min(max(center_idx + offset, 0), n - 1)
            channels.append(load_gray_slice(slice_paths[idx], img_size))
        return np.stack(channels, axis=0)

    return load_gray_slice(slice_paths[center_idx], img_size)[np.newaxis, ...]


def predict_slice(loaded: LoadedModel, slice_paths: list[Path], center_idx: int,
                   threshold: float = 0.5) -> np.ndarray:
    """Predict an integer label map for one slice.

    Returns an (H, W) array of class indices. For a multiclass head that is
    the per-pixel argmax over softmax probabilities; for a legacy binary
    head it is the thresholded sigmoid, giving 0/1 -- so both produce the
    same downstream contract.

    `slice_paths` is the full sorted slice list for the volume (used to
    build 2.5D windows); `center_idx` is the slice to predict.
    """
    arr = _build_input(loaded, slice_paths, center_idx)
    tensor = torch.from_numpy(arr).unsqueeze(0).to(loaded.device)  # (1, C, H, W)

    with torch.no_grad():
        with autocast(loaded.device.type, enabled=(loaded.device.type == "cuda")):
            logits = loaded.model(tensor).float()

    if logits.shape[1] >= 2:
        return logits.argmax(dim=1).squeeze(0).cpu().numpy().astype(np.uint8)
    probs = torch.sigmoid(logits)
    return (probs.squeeze(0).squeeze(0) >= threshold).cpu().numpy().astype(np.uint8)


def training_exposure(loaded: LoadedModel, volume_name: str) -> dict:
    """Was this volume seen while the checkpoint was trained?

    The supervisor's Gate 4 item 9: a demonstration report must state whether
    the demonstrated patient was ever used in training. A segmentation shown
    on a volume the model memorised looks far better than the model is, and a
    reader cannot tell the difference by eye -- so the report has to say it
    rather than leave it to be inferred.

    Matching is by prefix against the group ids the split recorded, because a
    volume directory is named for the volume while a group is named for the
    patient ("Subject_04" covers "Subject_04" and any per-eye or per-visit
    volume derived from it). A checkpoint whose metadata carries no split --
    a stub, or one trained before splits were recorded -- yields "unknown",
    which is reported as such and never silently as "not used".
    """
    split = loaded.metadata.get("split") or {}
    train_groups = split.get("train_groups")
    val_groups = split.get("val_groups")
    if train_groups is None and val_groups is None:
        return {
            "status": "unknown",
            "detail": ("This checkpoint records no training split, so whether the "
                        "volume was used in training cannot be determined."),
        }

    def matches(groups):
        return [g for g in (groups or [])
                if volume_name == g or volume_name.startswith(f"{g}_")
                or g.startswith(f"{volume_name}_")]

    in_train = matches(train_groups)
    in_val = matches(val_groups)
    if in_train:
        status, detail = "train", (
            f"This volume belongs to group {in_train[0]}, which was in the TRAINING "
            f"set of this checkpoint. The segmentation shown is a fit to data the "
            f"model saw, not a generalisation result.")
    elif in_val:
        status, detail = "validation", (
            f"This volume belongs to group {in_val[0]}, which was in the VALIDATION "
            f"set. It was not trained on, but it did influence model selection "
            f"(early stopping and checkpoint choice), so it is not fully held out.")
    else:
        status, detail = "unseen", (
            "This volume matches no group in the checkpoint's training or "
            "validation split, so the model did not see it.")
    return {
        "status": status,
        "detail": detail,
        "train_groups": train_groups,
        "val_groups": val_groups,
    }


def predict_volume(loaded: LoadedModel, volume_dir: Path, volume_name: str | None = None,
                    condition: str = "DME", primary_compartment: str = "IRF",
                    thresholds: Thresholds | None = None,
                    voxel_volume: float | None = None) -> dict:
    """Run inference over every slice in a volume directory, aggregate stats,
    and write overlay PNGs. Returns a summary dict (also used by the PDF report).

    Statistics are reported per fluid compartment as well as pooled. A single
    pooled "lesion volume" figure hides the clinically relevant distinction
    between IRF, SRF and PED -- these are different findings that drive
    different treatment decisions, so they are aggregated separately.

    `volume_name` keys the output directory. It must be supplied for
    uploaded volumes, whose slice directories are all named "images"
    (uploads/<volume_id>/images) and would otherwise collide.

    When the model has a compartment matching `primary_compartment`, a
    volume-level assessment is derived from the measurements and added under
    "assessment" -- see training/assessment.py. It is a thresholded
    measurement, not a diagnosis, and is omitted for models whose label
    scheme does not contain that compartment (e.g. legacy binary heads).
    """
    volume_dir = Path(volume_dir)
    slice_paths = sorted(volume_dir.glob("slice_*.png"))
    if not slice_paths:
        raise ValueError(f"No slices found in {volume_dir}")

    volume_name = volume_name or volume_dir.name
    overlay_dir = app_config.REPORTS_DIR / volume_name / "overlays"
    overlay_dir.mkdir(parents=True, exist_ok=True)

    num_classes = loaded.metadata["num_classes"]
    names = loaded.metadata["class_names"]
    fg = foreground_indices(num_classes)

    # For a binary head, class index 1 in the label map is the lesion but the
    # name list has a single entry at index 0; map indices to names uniformly.
    def name_for(idx: int) -> str:
        if num_classes == 1:
            return names[0]
        return names[idx]

    per_class_area = {name_for(c): [] for c in fg}
    per_slice_area = []
    lesion_slice_count = 0

    native_size = None

    for idx, slice_path in enumerate(slice_paths):
        labels = predict_slice(loaded, slice_paths, idx)

        # Count areas at the B-scan's own resolution, not the model's.
        # Prediction happens on a square IMG_SIZE grid, so counting there
        # would measure fluid in "model grid cells": the figure would scale
        # with IMG_SIZE, and two scans acquired at different resolutions
        # would be resized onto the same grid and report the same area for
        # different real extents. Any threshold calibrated on that quantity
        # is only valid at one image size and one acquisition setting.
        with Image.open(slice_path) as probe:
            width, height = probe.size
        native_size = (width, height)
        labels = _upsample_labels(labels, width, height)

        slice_total = 0
        for c in fg:
            area = int((labels == c).sum())
            per_class_area[name_for(c)].append(area)
            slice_total += area

        per_slice_area.append(slice_total)
        if slice_total > 0:
            lesion_slice_count += 1

        _save_overlay(slice_path, labels, overlay_dir / slice_path.name,
                       num_classes=num_classes, name_for=name_for, foreground=fg)

    total_volume_px = int(sum(per_slice_area))
    class_stats = {}
    for name, areas in per_class_area.items():
        total = int(sum(areas))
        present = sum(1 for a in areas if a > 0)
        class_stats[name] = {
            "total_volume_px": total,
            "slice_count": present,
            "mean_area_px": round(total / max(len(areas), 1), 2),
            "max_area_px": max(areas) if areas else 0,
        }

    # Volume-level finding derived from the measurements above. Skipped when
    # the checkpoint's label scheme has no matching compartment, rather than
    # silently keying the rule on the wrong class.
    # Is there a calibrated rule this request is entitled to use? The answer
    # is usually no, and the reason is recorded rather than the placeholder
    # being used as though no rule had ever been calibrated. See
    # training/calibration.py for the three tests a rule has to pass.
    rule = resolve_rule(loaded.metadata.get("checkpoint_sha256"),
                        compartment=primary_compartment)
    statistic_field = "total_volume_px"
    if rule.applied and thresholds is None:
        thresholds = rule.thresholds
        statistic_field = rule.statistic_field

    assessment = None
    if primary_compartment in class_stats:
        assessment = assess_volume(
            class_stats,
            condition=condition,
            primary_compartment=primary_compartment,
            thresholds=thresholds,
            voxel_volume=voxel_volume,
            statistic_field=statistic_field,
        ).as_dict()

    summary = {
        "volume_name": volume_name,
        "num_slices": len(slice_paths),
        # Areas and volumes are counted on the B-scan's own pixel grid, not
        # the model's IMG_SIZE grid, so the figures do not change if IMG_SIZE
        # changes. They remain pixel counts: comparable across scans of the
        # same dimensions, NOT across devices or acquisition settings with
        # different voxel spacing. Pass voxel_volume to assess_volume for
        # physical units.
        "measured_at": "native",
        # Which rule was in force, and -- when none was -- why not.
        "calibration_rule": rule.as_dict(),
        # Gate 4 item 9: a demonstration must say whether the model ever saw
        # this volume. See training_exposure().
        "training_exposure": training_exposure(loaded, volume_name),
        "slice_width": native_size[0] if native_size else None,
        "slice_height": native_size[1] if native_size else None,
        "lesion_slice_count": lesion_slice_count,
        "total_lesion_volume_px": total_volume_px,
        "mean_lesion_area_px": round(total_volume_px / max(len(slice_paths), 1), 2),
        "max_lesion_area_px": max(per_slice_area) if per_slice_area else 0,
        "class_stats": class_stats,
        "assessment": assessment,
        "num_classes": num_classes,
        "class_names": names,
        "overlay_dir": str(overlay_dir),
        "model_name": loaded.metadata["model_name"],
        "version": loaded.metadata["version"],
        "compute_mode": loaded.metadata["compute_mode"],
        "encoder_name": loaded.metadata["encoder_name"],
    }
    with open(overlay_dir.parent / "summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    return summary


def _upsample_labels(labels: np.ndarray, width: int, height: int) -> np.ndarray:
    """Resize an integer label map to (width, height) with NEAREST sampling.

    Nearest, never bilinear: a label map holds class indices, so interpolating
    between index 1 and index 3 yields index 2 -- a compartment the model
    never predicted. Nearest preserves the predicted set exactly.

    Upsampling adds no detail the model did not have. The boundary stays at
    the resolution it was predicted at and will look blocky against a sharp
    scan, which is honest: it shows the real precision of the prediction
    rather than implying a finer one.
    """
    if labels.shape == (height, width):
        return labels
    return np.asarray(
        Image.fromarray(labels.astype(np.uint8)).resize((width, height), Image.NEAREST)
    )


def _save_overlay(slice_path: Path, labels: np.ndarray, out_path: Path,
                   num_classes: int, name_for, foreground) -> None:
    """Save the original slice at NATIVE resolution with each compartment tinted.

    Colours come from training/labels.py so the overlay, the legend in the
    PDF report, and the UI all agree on which compartment is which.

    The prediction is made at ``IMG_SIZE`` (a square, typically 256) but the
    B-scan is not square -- Duke's are 768x496. Earlier this function resized
    the *scan down* to the label array, writing 128x128 overlays of 768x496
    images: a six-fold loss of lateral detail with the aspect ratio squashed
    from 1.55:1 to 1:1. The overlay is the evidence a reader checks the
    finding against, so it must not be the lowest-resolution artefact in the
    pipeline. The label map is therefore upsampled to the scan instead.

    Nearest-neighbour, never bilinear: a label map holds class indices, and
    interpolating between index 1 and index 3 yields index 2 -- a compartment
    the model never predicted. Nearest preserves the predicted set exactly.

    Upsampling does not recover detail the model never had; the boundary is
    still drawn at the resolution it was predicted at, and will look blocky
    against a sharp scan. That is honest: it shows the reader the real
    precision of the prediction rather than implying a finer one.
    """
    base = Image.open(slice_path).convert("L")
    width, height = base.size
    labels = _upsample_labels(labels, width, height)   # no-op when already native

    base_rgb = np.stack([np.asarray(base)] * 3, axis=-1).astype(np.float32)

    tinted = base_rgb.copy()
    for c in foreground:
        selection = labels == c
        if selection.any():
            tinted[selection] = class_color(name_for(c))

    blended = (0.6 * base_rgb + 0.4 * tinted).astype(np.uint8)
    Image.fromarray(blended).save(out_path)
