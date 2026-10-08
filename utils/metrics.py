"""Segmentation metrics: Dice coefficient and IoU, for numpy or torch inputs."""
from __future__ import annotations

from typing import Optional, Union

import numpy as np
import torch

ArrayLike = Union[np.ndarray, torch.Tensor]


def _as_bool_numpy(x: ArrayLike, threshold: float = 0.5) -> np.ndarray:
    if isinstance(x, torch.Tensor):
        x = x.detach().cpu().numpy()
    return np.asarray(x) >= threshold


def dice_coefficient(pred: ArrayLike, target: ArrayLike, threshold: float = 0.5, eps: float = 1e-7) -> float:
    """Dice = 2*|A∩B| / (|A|+|B|). Inputs are probabilities/logits-as-probs or binary masks."""
    p = _as_bool_numpy(pred, threshold)
    t = _as_bool_numpy(target, threshold)
    intersection = np.logical_and(p, t).sum()
    total = p.sum() + t.sum()
    if total == 0:
        return 1.0  # both empty -> perfect agreement
    return float((2.0 * intersection + eps) / (total + eps))


def iou_score(pred: ArrayLike, target: ArrayLike, threshold: float = 0.5, eps: float = 1e-7) -> float:
    """IoU = |A∩B| / |A∪B|."""
    p = _as_bool_numpy(pred, threshold)
    t = _as_bool_numpy(target, threshold)
    intersection = np.logical_and(p, t).sum()
    union = np.logical_or(p, t).sum()
    if union == 0:
        return 1.0
    return float((intersection + eps) / (union + eps))


def _as_index_numpy(x: ArrayLike) -> np.ndarray:
    if isinstance(x, torch.Tensor):
        x = x.detach().cpu().numpy()
    return np.asarray(x)


def per_class_dice(pred_labels: ArrayLike, target_labels: ArrayLike, num_classes: int,
                    eps: float = 1e-7) -> dict:
    """Dice for each class index, computed from integer label maps.

    Both inputs hold class indices (already argmax-ed), not probabilities.

    A class that is absent from BOTH prediction and target returns ``None``
    rather than 1.0. Scoring an absent compartment as perfect would inflate
    the macro average on the many RETOUCH volumes that contain only one or
    two of the three fluid types -- the caller decides how to handle the
    empty case (``macro_dice`` skips them).
    """
    p = _as_index_numpy(pred_labels)
    t = _as_index_numpy(target_labels)

    out = {}
    for c in range(num_classes):
        pc = p == c
        tc = t == c
        total = pc.sum() + tc.sum()
        if total == 0:
            out[c] = None
            continue
        intersection = np.logical_and(pc, tc).sum()
        out[c] = float((2.0 * intersection + eps) / (total + eps))
    return out


def macro_dice(pred_labels: ArrayLike, target_labels: ArrayLike, num_classes: int,
                include_background: bool = False) -> Optional[float]:
    """Mean Dice over classes present in the prediction or the ground truth.

    This is the lesion-wise macro Dice used as the primary accuracy
    endpoint: background excluded, absent compartments skipped rather than
    counted as perfect.

    Returns ``None`` when no foreground class appears in either the
    prediction or the target -- a correctly-predicted empty slice carries no
    information about segmentation quality, so the caller must skip it rather
    than score it.

    Returning 1.0 here instead would inflate the reported endpoint badly.
    32 of Duke's 110 annotated B-scans contain no fluid; scoring each of
    those as perfect lifts a true 0.50 to a reported 0.645, and hands a model
    that predicts background everywhere a free 0.291. Returning 0.0 would be
    equally wrong in the other direction, penalising a correct answer. The
    slice simply does not belong in the average.
    """
    scores = per_class_dice(pred_labels, target_labels, num_classes)
    start = 0 if include_background else 1
    vals = [v for c, v in scores.items() if c >= start and v is not None]
    if not vals:
        return None
    return float(sum(vals) / len(vals))


def logits_to_labels(logits: ArrayLike, threshold: float = 0.5) -> np.ndarray:
    """Convert model output to an integer label map.

    Multi-channel output (C >= 2) is argmax-ed over the channel axis;
    single-channel output is sigmoid-thresholded, preserving the legacy
    binary behaviour.
    """
    if isinstance(logits, torch.Tensor):
        arr = logits.detach().float()
        if arr.dim() >= 2 and arr.shape[1] >= 2:
            return arr.argmax(dim=1).cpu().numpy()
        return (torch.sigmoid(arr).squeeze(1) >= threshold).long().cpu().numpy()

    arr = np.asarray(logits)
    if arr.ndim >= 2 and arr.shape[1] >= 2:
        return arr.argmax(axis=1)
    return (arr.squeeze(1) >= threshold).astype(np.int64)
