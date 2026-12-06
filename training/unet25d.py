"""UNet2.5D: a 2D UNet whose input channels are a stack of neighboring slices.

Architecturally identical to UNet2D -- the "2.5D" trick is purely in how the
*input* is constructed (see training/datasets.py: `Oct25DDataset`), stacking
the center slice plus K slices above and below it as separate channels
(``in_channels = 2*K + 1``). This lets a 2D CNN pick up inter-slice context
without the memory cost of true 3D convolutions.
"""
from __future__ import annotations

from training.unet2d import UNet2D


class UNet25D(UNet2D):
    """Same network as UNet2D; kept as a distinct class for clarity in
    checkpoints/configs and to make the mode explicit at call sites.

    Args:
        encoder_name: "resnet18" or "resnet50".
        k_slices: half-window size; in_channels resolves to 2*k_slices + 1.
        num_classes: output channels (1 for binary lesion mask).
        pretrained: load ImageNet weights for the encoder.
        divide_stem: divide the tiled first-conv kernel by in_channels. This
            is the arm the stem-initialisation ablation varies, and it is the
            only thing that distinguishes the ablation from Arm B.
    """

    def __init__(self, encoder_name: str = "resnet18", k_slices: int = 3,
                 num_classes: int = 1, pretrained: bool = True,
                 divide_stem: bool = False):
        in_channels = 2 * k_slices + 1
        super().__init__(encoder_name=encoder_name, in_channels=in_channels,
                          num_classes=num_classes, pretrained=pretrained,
                          divide_stem=divide_stem)
        self.k_slices = k_slices
