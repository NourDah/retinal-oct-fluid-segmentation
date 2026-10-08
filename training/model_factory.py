"""Builds the correct model for a given COMPUTE_MODE + encoder choice.

Single source of truth used by both the training loop and the inference
pipeline so the two never disagree about architecture for a given mode.
"""
from __future__ import annotations

import torch.nn as nn

from training.unet2d import UNet2D
from training.unet25d import UNet25D
from training.unet3d import UNet3D


def build_model(compute_mode: str, encoder_name: str, k_slices: int = 3,
                 num_classes: int = 4, pretrained: bool = True) -> nn.Module:
    """Instantiate the segmentation model for the given compute mode.

    Args:
        compute_mode: "2D", "2.5D", or "3D".
        encoder_name: "resnet18" or "resnet50" (ignored for "3D", which
            uses a small from-scratch volumetric UNet -- see training/unet3d.py).
        k_slices: half-window for 2.5D slice stacking.
        num_classes: output head width. 4 = RETOUCH (background/IRF/SRF/PED,
            softmax); 1 = legacy binary sigmoid head. See training/labels.py.
        pretrained: load ImageNet weights for 2D/2.5D encoders.
    """
    if compute_mode == "2D":
        return UNet2D(encoder_name=encoder_name, in_channels=1,
                       num_classes=num_classes, pretrained=pretrained)
    if compute_mode == "2.5D":
        return UNet25D(encoder_name=encoder_name, k_slices=k_slices,
                        num_classes=num_classes, pretrained=pretrained)
    if compute_mode == "3D":
        return UNet3D(in_channels=1, num_classes=num_classes)
    raise ValueError(f"Unknown compute_mode: {compute_mode!r}")
