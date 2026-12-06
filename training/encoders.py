"""ResNet encoder factory for the UNet models.

Builds a torchvision resnet18/resnet50 backbone, optionally pretrained on
ImageNet, and adapts its first conv layer to accept an arbitrary number of
input channels (1 for plain 2D OCT slices, ``2*K+1`` for 2.5D slice stacks).

Weight adaptation strategy: when changing the first conv's in_channels away
from the pretrained 3 (RGB), we average the original 3-channel kernel
weights across the channel dimension to get a single-channel "grayscale"
kernel, then repeat/tile that averaged kernel across the new channel count.
This preserves the pretrained edge/texture filters reasonably well instead
of discarding them (the common approach for adapting RGB nets to
grayscale/medical inputs).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List

import torch
import torch.nn as nn
import torchvision.models as tvm

# Output channel counts per stage (conv1/layer1..layer4) for each backbone.
_STAGE_CHANNELS = {
    "resnet18": [64, 64, 128, 256, 512],
    "resnet50": [64, 256, 512, 1024, 2048],
}


def _adapt_first_conv(conv: nn.Conv2d, in_channels: int,
                       divide: bool = False) -> nn.Conv2d:
    """Return a new Conv2d with `in_channels` inputs, seeded from `conv`'s weights.

    `divide` is the variable of the stem-initialisation ablation. With
    `divide=False` -- the default, and what every reported fit used -- the
    averaged grayscale kernel is tiled across the new channel count unchanged,
    so a 7-channel stem receiving seven similar B-scans starts at roughly
    seven times the pre-activation scale a 1-channel stem starts at. With
    `divide=True` the tiled kernel is divided by the channel count, which
    holds the summed response at the 1-channel scale.

    Neither is obviously the right choice. What matters for the two-arm
    comparison is that it is a second difference between the arms besides the
    input dimensionality under test, so it is measured rather than assumed
    away.
    """
    if in_channels == conv.in_channels:
        return conv

    new_conv = nn.Conv2d(
        in_channels,
        conv.out_channels,
        kernel_size=conv.kernel_size,
        stride=conv.stride,
        padding=conv.padding,
        bias=conv.bias is not None,
    )

    with torch.no_grad():
        # Average pretrained RGB kernels down to a single-channel kernel, then
        # tile to the new channel count. Tiling alone does NOT preserve the
        # overall filter magnitude: n copies of one kernel, over n channels
        # holding near-identical images, sum to about n times the original
        # response. `divide` restores it. The default does not, because that
        # is what the reported fits ran.
        averaged = conv.weight.data.mean(dim=1, keepdim=True)  # (out_c, 1, kh, kw)
        tiled = averaged.repeat(1, in_channels, 1, 1)
        if divide:
            tiled = tiled / float(in_channels)
        new_conv.weight.data.copy_(tiled)
        if conv.bias is not None:
            new_conv.bias.data.copy_(conv.bias.data)

    return new_conv


class ResNetEncoder(nn.Module):
    """Wraps a torchvision ResNet, exposing multi-scale feature maps for UNet skips.

    forward() returns a list of 5 feature maps at strides [2, 4, 8, 16, 32]
    relative to the input, matching (stem, layer1, layer2, layer3, layer4).
    """

    def __init__(self, name: str, in_channels: int, pretrained: bool = True,
                 divide_stem: bool = False):
        super().__init__()
        if name not in _STAGE_CHANNELS:
            raise ValueError(f"Unsupported encoder '{name}', expected one of {list(_STAGE_CHANNELS)}")
        self.name = name
        self.out_channels: List[int] = _STAGE_CHANNELS[name]

        weights = None
        if pretrained:
            weights = {
                "resnet18": tvm.ResNet18_Weights.IMAGENET1K_V1,
                "resnet50": tvm.ResNet50_Weights.IMAGENET1K_V2,
            }[name]
        backbone = getattr(tvm, name)(weights=weights)

        backbone.conv1 = _adapt_first_conv(backbone.conv1, in_channels,
                                            divide=divide_stem)

        self.stem = nn.Sequential(backbone.conv1, backbone.bn1, backbone.relu)
        self.pool = backbone.maxpool
        self.layer1 = backbone.layer1
        self.layer2 = backbone.layer2
        self.layer3 = backbone.layer3
        self.layer4 = backbone.layer4

    def forward(self, x: torch.Tensor) -> List[torch.Tensor]:
        x0 = self.stem(x)          # stride 2
        x1 = self.layer1(self.pool(x0))  # stride 4
        x2 = self.layer2(x1)       # stride 8
        x3 = self.layer3(x2)       # stride 16
        x4 = self.layer4(x3)       # stride 32
        return [x0, x1, x2, x3, x4]


@dataclass
class EncoderSpec:
    name: str
    in_channels: int
    pretrained: bool = True
    # Off by default: every fit reported in the thesis and the manuscript was
    # run with the tiled stem undivided. See _adapt_first_conv.
    divide_stem: bool = False


def build_encoder(spec: EncoderSpec) -> ResNetEncoder:
    """Factory entry point used by the UNet models and training code."""
    return ResNetEncoder(spec.name, spec.in_channels, spec.pretrained,
                          divide_stem=spec.divide_stem)
