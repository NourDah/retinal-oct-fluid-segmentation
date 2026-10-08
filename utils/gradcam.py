"""Minimal Grad-CAM implementation for explainability on the UNet encoder.

Hooks the last encoder block (layer4) to capture activations + gradients,
then produces a coarse class-activation heatmap showing which image regions
most influenced the (mean) predicted mask activation. This is a diagnostic
aid, not a clinical explanation -- keep that framing in the UI.
"""
from __future__ import annotations

from typing import Optional

import numpy as np
import torch
import torch.nn.functional as F


class GradCAM:
    def __init__(self, model: torch.nn.Module, target_layer: Optional[torch.nn.Module] = None):
        self.model = model
        self.target_layer = target_layer or model.encoder.layer4
        self._activations: Optional[torch.Tensor] = None
        self._gradients: Optional[torch.Tensor] = None

        self._fwd_handle = self.target_layer.register_forward_hook(self._save_activation)
        self._bwd_handle = self.target_layer.register_full_backward_hook(self._save_gradient)

    def _save_activation(self, module, inputs, output):
        self._activations = output.detach()

    def _save_gradient(self, module, grad_input, grad_output):
        self._gradients = grad_output[0].detach()

    def __call__(self, image: torch.Tensor) -> np.ndarray:
        """image: (1, C, H, W) tensor, requires no pre-set requires_grad.

        Returns a (H, W) heatmap normalized to [0, 1], resized to the input
        spatial size.

        An all-zero heatmap is a legitimate result, not a failure: it means
        every gradient-weighted activation was negative and the ReLU
        suppressed it. Untrained / barely-trained checkpoints do this
        routinely -- run Grad-CAM against a properly converged model.
        """
        was_training = self.model.training
        self.model.eval()
        image = image.clone().requires_grad_(True)

        logits = self.model(image)
        score = torch.sigmoid(logits).mean()

        self.model.zero_grad(set_to_none=True)
        score.backward()

        if self._activations is None or self._gradients is None:
            raise RuntimeError("Grad-CAM hooks did not fire; check target_layer")

        weights = self._gradients.mean(dim=(2, 3), keepdim=True)  # (1, C, 1, 1)
        cam = F.relu((weights * self._activations).sum(dim=1, keepdim=True))  # (1, 1, h, w)
        cam = F.interpolate(cam, size=image.shape[-2:], mode="bilinear", align_corners=False)
        cam = cam.squeeze().cpu().numpy()

        cam_min, cam_max = cam.min(), cam.max()
        if cam_max - cam_min > 1e-8:
            cam = (cam - cam_min) / (cam_max - cam_min)
        else:
            cam = np.zeros_like(cam)

        if was_training:
            self.model.train()
        return cam

    def remove(self) -> None:
        self._fwd_handle.remove()
        self._bwd_handle.remove()
