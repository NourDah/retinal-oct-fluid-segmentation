"""GPU detection and compute-mode / encoder selection logic.

Detection order:
    1. ``GPU_VRAM_GB`` environment variable (manual override, value in GB).
    2. ``torch.cuda`` (if CUDA is available in this environment).
    3. ``nvidia-smi`` subprocess fallback (works even if the installed torch
       build has no CUDA support but the driver/tooling is present).
    4. ``None`` -> treated as CPU-only, which forces the safest (2D) settings.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from typing import Optional, Tuple

# Thresholds are intentionally centralized here so they are easy to tune.
# All can be overridden via environment variables -- see app/config.py.
COMPUTE_MODE_2D_MAX_GB = 3.0     # < this -> "2D"
COMPUTE_MODE_25D_MAX_GB = 11.0   # [2D_MAX, this) -> "2.5D", >= this -> "3D"
DEFAULT_RESNET50_MIN_VRAM_GB = 6.0


def _vram_from_env() -> Optional[float]:
    """Manual override: ``GPU_VRAM_GB=8`` forces detection to report 8GB."""
    raw = os.environ.get("GPU_VRAM_GB")
    if raw is None or raw.strip() == "":
        return None
    try:
        return float(raw)
    except ValueError:
        print(f"[gpu] WARNING: could not parse GPU_VRAM_GB={raw!r} as a float, ignoring")
        return None


def _vram_from_torch() -> Optional[float]:
    try:
        import torch
    except ImportError:
        return None
    try:
        if not torch.cuda.is_available():
            return None
        props = torch.cuda.get_device_properties(0)
        return round(props.total_memory / (1024 ** 3), 2)
    except Exception as exc:  # pragma: no cover - defensive, driver quirks
        print(f"[gpu] torch.cuda detection failed: {exc}")
        return None


def _vram_from_nvidia_smi() -> Optional[float]:
    nvidia_smi = shutil.which("nvidia-smi")
    if nvidia_smi is None:
        return None
    try:
        out = subprocess.run(
            [nvidia_smi, "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        )
        first_line = out.stdout.strip().splitlines()[0].strip()
        mb = float(first_line)
        return round(mb / 1024, 2)
    except Exception as exc:  # pragma: no cover - defensive, environment quirks
        print(f"[gpu] nvidia-smi detection failed: {exc}")
        return None


def detect_gpu_vram_gb() -> Tuple[Optional[float], str]:
    """Return (VRAM in GB, detection source).

    Precedence: env override > torch.cuda > nvidia-smi > None (CPU-only).
    Source is one of: "env", "torch", "nvidia-smi", "none".
    """
    override = _vram_from_env()
    if override is not None:
        print(f"[gpu] Using GPU_VRAM_GB override from environment: {override} GB")
        return override, "env"

    vram = _vram_from_torch()
    if vram is not None:
        print(f"[gpu] Detected {vram} GB VRAM via torch.cuda")
        return vram, "torch"

    vram = _vram_from_nvidia_smi()
    if vram is not None:
        print(f"[gpu] Detected {vram} GB VRAM via nvidia-smi fallback")
        return vram, "nvidia-smi"

    print("[gpu] No GPU detected (torch.cuda unavailable and nvidia-smi not found/failed). "
          "Falling back to CPU-safe 2D settings.")
    return None, "none"


def compute_mode_for_vram(vram_gb: Optional[float]) -> str:
    """Map detected VRAM to a compute mode: '2D', '2.5D', or '3D'.

    Rules (configurable via COMPUTE_MODE_2D_MAX_GB / COMPUTE_MODE_25D_MAX_GB
    above):
        no GPU or vram_gb < 3   -> "2D"
        3 <= vram_gb < 11        -> "2.5D"
        vram_gb >= 11            -> "3D"
    """
    if vram_gb is None or vram_gb < COMPUTE_MODE_2D_MAX_GB:
        return "2D"
    if vram_gb < COMPUTE_MODE_25D_MAX_GB:
        return "2.5D"
    return "3D"


def encoder_name_for_vram(vram_gb: Optional[float]) -> str:
    """Choose resnet18 vs resnet50 based on VRAM, honoring overrides.

    - ``ENCODER_OVERRIDE`` env var ("resnet18" | "resnet50") wins outright.
    - Otherwise: resnet50 if vram_gb >= RESNET50_MIN_VRAM_GB (default 6GB
      GB, itself overridable via the ``RESNET50_MIN_VRAM_GB`` env var),
      else resnet18.
    """
    override = os.environ.get("ENCODER_OVERRIDE", "").strip().lower()
    if override in ("resnet18", "resnet50"):
        print(f"[gpu] Using ENCODER_OVERRIDE from environment: {override}")
        return override
    if override:
        print(f"[gpu] WARNING: ignoring invalid ENCODER_OVERRIDE={override!r} "
              f"(expected 'resnet18' or 'resnet50')")

    min_vram_for_r50 = DEFAULT_RESNET50_MIN_VRAM_GB
    raw_threshold = os.environ.get("RESNET50_MIN_VRAM_GB")
    if raw_threshold:
        try:
            min_vram_for_r50 = float(raw_threshold)
        except ValueError:
            print(f"[gpu] WARNING: could not parse RESNET50_MIN_VRAM_GB={raw_threshold!r}, "
                  f"using default {DEFAULT_RESNET50_MIN_VRAM_GB}")

    if vram_gb is not None and vram_gb >= min_vram_for_r50:
        return "resnet50"
    return "resnet18"


def encoder_likely_exceeds_vram(encoder_name: str, vram_gb: Optional[float]) -> bool:
    """Heuristic warning check for a manually-selected encoder.

    Rough rules of thumb for typical batch sizes used in this app:
    resnet50 wants >= ~4GB to be safe, resnet18 wants >= ~2GB. These are
    intentionally conservative estimates for UI warnings only, not hard
    limits enforced by training.
    """
    if vram_gb is None:
        return encoder_name == "resnet50"  # CPU-only: resnet50 will be very slow/heavy
    rough_min = {"resnet50": 4.0, "resnet18": 2.0}.get(encoder_name, 0.0)
    return vram_gb < rough_min


def resolve_device() -> str:
    """The device training/inference will actually run on.

    Note this is independent of GPU_VRAM_GB: setting that env var to
    simulate a large GPU on a CPU-only machine changes COMPUTE_MODE and
    ENCODER_NAME (useful for testing the selection logic) but the work
    still runs on CPU.
    """
    try:
        import torch
        return "cuda" if torch.cuda.is_available() else "cpu"
    except ImportError:
        return "cpu"


@dataclass(frozen=True)
class GPUInfo:
    vram_gb: Optional[float]
    compute_mode: str
    encoder_name: str
    device: str
    detection_source: str = "none"

    def as_dict(self) -> dict:
        return {
            "gpu_vram_gb": self.vram_gb,
            "compute_mode": self.compute_mode,
            "encoder_name": self.encoder_name,
            "device": self.device,
            "detection_source": self.detection_source,
        }


def resolve_gpu_info() -> GPUInfo:
    """Run full detection and return the resolved GPU/compute configuration."""
    vram_gb, source = detect_gpu_vram_gb()
    info = GPUInfo(
        vram_gb=vram_gb,
        compute_mode=compute_mode_for_vram(vram_gb),
        encoder_name=encoder_name_for_vram(vram_gb),
        device=resolve_device(),
        detection_source=source,
    )
    print(f"[gpu] GPU_VRAM_GB={info.vram_gb} COMPUTE_MODE={info.compute_mode} "
          f"ENCODER_NAME={info.encoder_name} DEVICE={info.device} SOURCE={info.detection_source}")
    return info
