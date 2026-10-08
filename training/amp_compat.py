"""Mixed-precision helpers with cross-version PyTorch compatibility.

`torch.cuda.amp.autocast` / `torch.cuda.amp.GradScaler` are deprecated in
favour of the device-generic `torch.amp.*` API, but the new signatures only
landed in newer releases. These wrappers pick whichever is available so the
same training code runs on torch 2.1 through current versions without
emitting FutureWarnings.
"""
from __future__ import annotations

import torch


def autocast(device_type: str, enabled: bool = True):
    """Return an autocast context manager for the given device type."""
    if hasattr(torch, "amp") and hasattr(torch.amp, "autocast"):
        return torch.amp.autocast(device_type, enabled=enabled)
    return torch.cuda.amp.autocast(enabled=enabled)  # pragma: no cover - legacy torch


def make_grad_scaler(device_type: str, enabled: bool = True):
    """Return a GradScaler. Scaling is a no-op when `enabled` is False (CPU runs)."""
    if hasattr(torch, "amp") and hasattr(torch.amp, "GradScaler"):
        try:
            return torch.amp.GradScaler(device_type, enabled=enabled)
        except TypeError:  # pragma: no cover - signature differences across versions
            pass
    return torch.cuda.amp.GradScaler(enabled=enabled)
