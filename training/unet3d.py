"""Minimal 3D UNet stub for COMPUTE_MODE="3D" (high-VRAM GPUs, >=11GB).

This is intentionally small (no pretrained-3D-backbone dependency) since
true volumetric pretraining is out of scope for this scaffold -- it exists
so the "3D" compute-mode path is runnable end-to-end (training + inference)
on a demo/synthetic dataset. Swap in a stronger backbone (e.g. a 3D ResNet
or MONAI's UNet) for real experiments; the training loop and inference
pipeline only depend on this module's input/output shape contract:
input (B, 1, D, H, W) -> output (B, num_classes, D, H, W).
"""
from __future__ import annotations

import torch
import torch.nn as nn


class ConvBlock3D(nn.Module):
    def __init__(self, in_channels: int, out_channels: int):
        super().__init__()
        self.block = nn.Sequential(
            nn.Conv3d(in_channels, out_channels, 3, padding=1, bias=False),
            nn.BatchNorm3d(out_channels),
            nn.ReLU(inplace=True),
            nn.Conv3d(out_channels, out_channels, 3, padding=1, bias=False),
            nn.BatchNorm3d(out_channels),
            nn.ReLU(inplace=True),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.block(x)


class UNet3D(nn.Module):
    """Small volumetric UNet: 3 down/up stages, no pretrained encoder.

    Kept deliberately shallow (base_channels=16 by default) to fit on
    high-VRAM-but-not-unlimited GPUs at the modest volume sizes used by
    this demo app (see app/config.py IMG_SIZE for the 3D tier).
    """

    def __init__(self, in_channels: int = 1, num_classes: int = 1, base_channels: int = 16):
        super().__init__()
        c = base_channels
        self.enc1 = ConvBlock3D(in_channels, c)
        self.enc2 = ConvBlock3D(c, c * 2)
        self.enc3 = ConvBlock3D(c * 2, c * 4)
        self.pool = nn.MaxPool3d(2)

        self.bottleneck = ConvBlock3D(c * 4, c * 8)

        self.up3 = nn.ConvTranspose3d(c * 8, c * 4, kernel_size=2, stride=2)
        self.dec3 = ConvBlock3D(c * 8, c * 4)
        self.up2 = nn.ConvTranspose3d(c * 4, c * 2, kernel_size=2, stride=2)
        self.dec2 = ConvBlock3D(c * 4, c * 2)
        self.up1 = nn.ConvTranspose3d(c * 2, c, kernel_size=2, stride=2)
        self.dec1 = ConvBlock3D(c * 2, c)

        self.head = nn.Conv3d(c, num_classes, kernel_size=1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        e1 = self.enc1(x)
        e2 = self.enc2(self.pool(e1))
        e3 = self.enc3(self.pool(e2))

        b = self.bottleneck(self.pool(e3))

        d3 = self.dec3(torch.cat([self.up3(b), e3], dim=1))
        d2 = self.dec2(torch.cat([self.up2(d3), e2], dim=1))
        d1 = self.dec1(torch.cat([self.up1(d2), e1], dim=1))

        return self.head(d1)
