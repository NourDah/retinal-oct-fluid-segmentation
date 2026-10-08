"""Label scheme for OCT fluid segmentation -- single source of truth.

The default is the RETOUCH benchmark taxonomy (Bogunovic et al., IEEE TMI
2019), which provides voxel-wise annotations for three fluid compartments
across three device vendors:

    0  background
    1  IRF   intraretinal fluid
    2  SRF   subretinal fluid
    3  PED   pigment epithelial detachment

Everything downstream -- the model head width, the loss, the metrics, the
overlay colours, and the report -- reads the scheme from here so the three
compartments can never silently collapse into a single foreground channel.

Binary (``num_classes=1``) remains supported so that checkpoints trained
before the multiclass migration still load and run; see
``training.inference.load_checkpoint``, which reads ``num_classes`` from a
checkpoint's metadata and defaults to 1 when the key is absent.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

# Index -> short name. Index position IS the integer label in the mask PNGs.
RETOUCH_CLASSES: List[str] = ["background", "IRF", "SRF", "PED"]

RETOUCH_LONG_NAMES: Dict[str, str] = {
    "background": "Background",
    "IRF": "Intraretinal fluid",
    "SRF": "Subretinal fluid",
    "PED": "Pigment epithelial detachment",
}

# Overlay colours (R, G, B). Chosen to stay distinguishable against the
# grayscale B-scan and from each other in both print and screen.
RETOUCH_COLORS: Dict[str, Tuple[int, int, int]] = {
    "background": (0, 0, 0),
    "IRF": (255, 70, 70),      # red
    "SRF": (70, 150, 255),     # blue
    "PED": (255, 195, 60),     # amber
}

# Used when a legacy binary checkpoint is loaded.
BINARY_CLASSES: List[str] = ["lesion"]
BINARY_COLORS: Dict[str, Tuple[int, int, int]] = {"lesion": (255, 70, 70)}


def class_names(num_classes: int) -> List[str]:
    """Names for a head of width ``num_classes``.

    ``num_classes == 1`` is the legacy binary head (one sigmoid channel, no
    explicit background class). Anything >= 2 is a softmax head whose index
    0 is background.
    """
    if num_classes == 1:
        return list(BINARY_CLASSES)
    if num_classes <= len(RETOUCH_CLASSES):
        return RETOUCH_CLASSES[:num_classes]
    # Unknown wider scheme: keep the known prefix, then generic names.
    extra = [f"class_{i}" for i in range(len(RETOUCH_CLASSES), num_classes)]
    return RETOUCH_CLASSES + extra


def foreground_indices(num_classes: int) -> List[int]:
    """Indices that count towards lesion-wise (macro) Dice.

    Background is excluded for multiclass heads: including it would let a
    model score highly simply by predicting empty volumes, which is exactly
    the failure mode a fluid-segmentation metric must not reward.
    """
    if num_classes == 1:
        return [0]
    return list(range(1, num_classes))


def class_color(name: str) -> Tuple[int, int, int]:
    if name in RETOUCH_COLORS:
        return RETOUCH_COLORS[name]
    if name in BINARY_COLORS:
        return BINARY_COLORS[name]
    return (255, 70, 70)


def long_name(name: str) -> str:
    return RETOUCH_LONG_NAMES.get(name, name)
