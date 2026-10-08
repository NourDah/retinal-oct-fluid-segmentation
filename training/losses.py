"""Segmentation losses: soft Dice + BCE, combined for stable training."""
from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F


class DiceLoss(nn.Module):
    def __init__(self, smooth: float = 1.0):
        super().__init__()
        self.smooth = smooth

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        probs = torch.sigmoid(logits)
        probs = probs.reshape(probs.size(0), -1)
        targets = targets.reshape(targets.size(0), -1)

        intersection = (probs * targets).sum(dim=1)
        union = probs.sum(dim=1) + targets.sum(dim=1)
        dice = (2 * intersection + self.smooth) / (union + self.smooth)
        return 1.0 - dice.mean()


class BCEDiceLoss(nn.Module):
    """Weighted sum of BCE-with-logits and soft Dice loss.

    bce_weight=0.5 / dice_weight=0.5 by default -- a common, robust default
    for medical segmentation where masks can be small/imbalanced (Dice
    handles imbalance, BCE gives smooth per-pixel gradients).
    """

    def __init__(self, bce_weight: float = 0.5, dice_weight: float = 0.5, smooth: float = 1.0):
        super().__init__()
        self.bce_weight = bce_weight
        self.dice_weight = dice_weight
        self.dice = DiceLoss(smooth=smooth)

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        bce = F.binary_cross_entropy_with_logits(logits, targets)
        dice = self.dice(logits, targets)
        return self.bce_weight * bce + self.dice_weight * dice


class MulticlassDiceCELoss(nn.Module):
    """Weighted sum of cross-entropy and macro soft Dice for a softmax head.

    Expects ``logits`` shaped (B, C, *spatial) and integer ``targets``
    shaped (B, *spatial) holding class indices -- so it works unchanged for
    2D/2.5D (B, C, H, W) and 3D (B, C, D, H, W).

    Background is excluded from the Dice term by default. RETOUCH volumes
    are overwhelmingly background, and including it would let the Dice
    component saturate near 1.0 while the fluid compartments -- the
    clinically meaningful output -- stay unlearned. Cross-entropy still
    supervises background pixels, so they are not ignored, merely kept out
    of the overlap statistic.

    ``class_weights`` (length C) can up-weight rare compartments in the CE
    term; PED and SRF are far less frequent than IRF in RETOUCH.
    """

    def __init__(self, num_classes: int, ce_weight: float = 0.5, dice_weight: float = 0.5,
                 smooth: float = 1.0, include_background_in_dice: bool = False,
                 class_weights: torch.Tensor | None = None,
                 presence_threshold: float = 0.5):
        super().__init__()
        if num_classes < 2:
            raise ValueError(
                f"MulticlassDiceCELoss needs num_classes >= 2, got {num_classes}. "
                f"Use BCEDiceLoss for a single-channel binary head."
            )
        self.num_classes = num_classes
        self.ce_weight = ce_weight
        self.dice_weight = dice_weight
        self.smooth = smooth
        self.include_background_in_dice = include_background_in_dice
        # Predicted probability mass, in pixels, above which a class counts as
        # "predicted" for presence. Half a pixel: enough to ignore numerical
        # leakage from softmax, low enough to catch a genuine hallucination.
        self.presence_threshold = presence_threshold
        self.register_buffer(
            "class_weights",
            class_weights if class_weights is not None else torch.ones(num_classes),
        )

    def _soft_dice(self, probs: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        """Macro soft Dice over foreground classes, skipping absent ones.

        A class absent from both the target and the prediction scores near
        1.0 -- the smoothing term divided by itself -- and averaging it in
        dilutes the gradient on the classes that are actually present. On
        Duke DME, where only IRF occurs, two of the three foreground
        compartments are always absent, so two thirds of the Dice term would
        be constant padding and the loss would report ~0.63 while IRF sat at
        0.06. Absent classes are therefore excluded, mirroring what
        `utils.metrics.per_class_dice` already does for the reported metric.

        A class absent from the target but *predicted* is kept, so that
        hallucinating a compartment is still penalised.
        """
        b, c = probs.shape[0], probs.shape[1]
        one_hot = F.one_hot(targets.long(), num_classes=c)          # (B, *spatial, C)
        one_hot = one_hot.permute(0, -1, *range(1, one_hot.dim() - 1)).float()  # (B, C, *spatial)

        probs_flat = probs.reshape(b, c, -1)
        target_flat = one_hot.reshape(b, c, -1)

        intersection = (probs_flat * target_flat).sum(dim=2)
        denom = probs_flat.sum(dim=2) + target_flat.sum(dim=2)
        dice = (2 * intersection + self.smooth) / (denom + self.smooth)  # (B, C)

        start = 0 if self.include_background_in_dice else 1
        dice = dice[:, start:]

        target_mass = target_flat.sum(dim=2)[:, start:]
        pred_mass = probs_flat.sum(dim=2)[:, start:]
        present = (target_mass > 0) | (pred_mass > self.presence_threshold)

        # Per-sample mean over present classes only. A sample with no
        # foreground at all (pure background, and nothing predicted)
        # contributes no Dice term rather than a spurious perfect score.
        counts = present.sum(dim=1)
        per_sample = (dice * present).sum(dim=1) / counts.clamp(min=1)
        scored = counts > 0
        if not bool(scored.any()):
            return probs.sum() * 0.0      # keeps the graph connected
        return 1.0 - per_sample[scored].mean()

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        targets = targets.long()
        ce = F.cross_entropy(logits, targets, weight=self.class_weights.to(logits.dtype))
        dice = self._soft_dice(torch.softmax(logits, dim=1), targets)
        return self.ce_weight * ce + self.dice_weight * dice


def compute_class_weights(dataset, num_classes: int, max_items: int = 200,
                           power: float = 0.5, cap: float = 50.0,
                           seed: int = 42) -> torch.Tensor:
    """Frequency-balanced cross-entropy weights, measured from the data.

    OCT volumes are overwhelmingly background -- above 99% of pixels in this
    project's data -- so an unweighted cross-entropy is minimised by
    predicting background everywhere. That is the background collapse in the
    existing checkpoints, where IRF Dice sat at exactly 0.0 after 36 epochs
    while background reached 0.998.

    Weights are ``(1 / frequency) ** power``, normalised to mean 1.0 so the
    loss keeps its usual scale, then clamped to ``[1/cap, cap]``.

    ``power`` controls how hard the correction bites. Full inverse frequency
    (``power=1.0``) spans three orders of magnitude on this data and drives
    background's weight so low that cross-entropy effectively stops
    supervising it, which trades the collapse for the opposite failure --
    fluid predicted everywhere. The default ``0.5`` (inverse square root)
    compresses that range while preserving the ordering between compartments,
    so a compartment twice as rare still earns a larger weight. The clamp is
    a safety net for a near-empty class, not the main effect; at the default
    power it should not bind.

    A class absent from the sample gets the maximum weight rather than
    infinity -- it may still appear in unsampled items, and the model should
    not be free to ignore it.

    Args:
        dataset: any dataset (or Subset) from training/datasets.py. Pass the
            TRAINING subset only -- measuring frequencies on validation data
            leaks label statistics across the split.
        max_items: cap on items sampled; counting every pixel of a large
            dataset is slow and adds nothing once frequencies stabilise.
    """
    import random as _random

    n = len(dataset)
    if n == 0:
        return torch.ones(num_classes)

    indices = list(range(n))
    if n > max_items:
        indices = _random.Random(seed).sample(indices, max_items)

    counts = torch.zeros(num_classes, dtype=torch.float64)
    for i in indices:
        _, target = dataset[i]
        counts += torch.bincount(target.reshape(-1).long(),
                                  minlength=num_classes)[:num_classes].double()

    total = counts.sum()
    if total <= 0:
        return torch.ones(num_classes)

    freq = counts / total
    raw = torch.where(
        freq > 0,
        (1.0 / freq.clamp(min=1e-12)) ** power,
        torch.full_like(freq, float("inf")),
    )
    # Absent classes take the largest observed weight, not infinity.
    finite_max = raw[torch.isfinite(raw)].max() if torch.isfinite(raw).any() else torch.tensor(1.0)
    raw = torch.where(torch.isfinite(raw), raw, finite_max)

    weights = raw / raw.mean()                  # keep the loss scale familiar
    return weights.clamp(min=1.0 / cap, max=cap).float()


def describe_class_weights(weights: torch.Tensor, names: list[str]) -> str:
    """One-line summary for logs and the run record."""
    return ", ".join(f"{n}={w:.2f}" for n, w in zip(names, weights.tolist()))


def build_loss(num_classes: int, **kwargs) -> nn.Module:
    """Pick the loss matching the head width.

    Keeps the binary path intact for legacy checkpoints while making the
    multiclass head the default for new training runs.
    """
    if num_classes == 1:
        return BCEDiceLoss(**kwargs)
    return MulticlassDiceCELoss(num_classes=num_classes, **kwargs)
