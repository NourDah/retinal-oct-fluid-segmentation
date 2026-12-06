"""UNet with a ResNet encoder and a lightweight upsampling decoder.

Used directly for COMPUTE_MODE="2D" (in_channels=1, single OCT slice) and
reused as-is for COMPUTE_MODE="2.5D" (in_channels=2*K+1 stacked slices) --
the only difference between the two modes is the encoder's input channel
count, handled by `training.encoders.build_encoder`.
"""
from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F

from training.encoders import EncoderSpec, ResNetEncoder, build_encoder


class DecoderBlock(nn.Module):
    def __init__(self, in_channels: int, skip_channels: int, out_channels: int):
        super().__init__()
        self.conv1 = nn.Conv2d(in_channels + skip_channels, out_channels, 3, padding=1, bias=False)
        self.bn1 = nn.BatchNorm2d(out_channels)
        self.conv2 = nn.Conv2d(out_channels, out_channels, 3, padding=1, bias=False)
        self.bn2 = nn.BatchNorm2d(out_channels)
        self.act = nn.ReLU(inplace=True)

    def forward(self, x: torch.Tensor, skip: torch.Tensor | None) -> torch.Tensor:
        x = F.interpolate(x, scale_factor=2, mode="bilinear", align_corners=False)
        if skip is not None:
            if x.shape[-2:] != skip.shape[-2:]:
                x = F.interpolate(x, size=skip.shape[-2:], mode="bilinear", align_corners=False)
            x = torch.cat([x, skip], dim=1)
        x = self.act(self.bn1(self.conv1(x)))
        x = self.act(self.bn2(self.conv2(x)))
        return x


class UNet2D(nn.Module):
    """Encoder-decoder segmentation network.

    Args:
        encoder_name: "resnet18" or "resnet50".
        in_channels: 1 for plain 2D slices, 2*K+1 for 2.5D slice stacks.
        num_classes: output channels (1 for binary lesion mask).
        pretrained: load ImageNet weights for the encoder.
        divide_stem: divide the tiled first-conv kernel by in_channels.
            False for every reported fit; True only in the stem-initialisation
            ablation. See training/encoders.py::_adapt_first_conv.
    """

    def __init__(self, encoder_name: str = "resnet18", in_channels: int = 1,
                 num_classes: int = 1, pretrained: bool = True,
                 divide_stem: bool = False):
        super().__init__()
        self.encoder: ResNetEncoder = build_encoder(
            EncoderSpec(encoder_name, in_channels, pretrained,
                         divide_stem=divide_stem))
        enc_ch = self.encoder.out_channels  # [c0, c1, c2, c3, c4] at strides [2,4,8,16,32]

        decoder_channels = [256, 128, 64, 32]
        self.dec4 = DecoderBlock(enc_ch[4], enc_ch[3], decoder_channels[0])
        self.dec3 = DecoderBlock(decoder_channels[0], enc_ch[2], decoder_channels[1])
        self.dec2 = DecoderBlock(decoder_channels[1], enc_ch[1], decoder_channels[2])
        self.dec1 = DecoderBlock(decoder_channels[2], enc_ch[0], decoder_channels[3])

        self.final_upsample = nn.Upsample(scale_factor=2, mode="bilinear", align_corners=False)
        self.head = nn.Conv2d(decoder_channels[3], num_classes, kernel_size=1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        input_size = x.shape[-2:]
        x0, x1, x2, x3, x4 = self.encoder(x)

        d = self.dec4(x4, x3)
        d = self.dec3(d, x2)
        d = self.dec2(d, x1)
        d = self.dec1(d, x0)
        d = self.final_upsample(d)

        logits = self.head(d)
        if logits.shape[-2:] != input_size:
            logits = F.interpolate(logits, size=input_size, mode="bilinear", align_corners=False)
        return logits
