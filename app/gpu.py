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

# ---------------------------------------------------------------------------
# Host memory, for machines with no GPU.
#
# Until now selection looked only at VRAM, so every CPU-only host received the
# same answer: resnet18, because `vram_gb is None` failed the resnet50 test. A
# laptop with 64 GB of RAM and one with 4 GB were treated identically, and the
# machine's actual capacity never entered the decision.
#
# The figures below are not estimates. They are this study's measured peak
# resident memory, from five interleaved repeats of one identical fit per arm
# (Chapter IV, the instrument study), and the variability is the spread
# observed across repeats of a bit-identical fit on this host.
# ---------------------------------------------------------------------------
MEASURED_PEAK_MB = {
    "resnet18": 997.7,    # 2D, ResNet-18   - median of 5 repeats
    "resnet50": 1728.4,   # 2D, ResNet-50   - median of 5 repeats
}
MEASURED_PEAK_VARIABILITY_MB = 142.5   # widest spread seen on an identical fit

# What the rest of the machine needs while a fit runs: the operating system,
# the browser the interface is being read in, and anything else the operator
# has open. Conservative, and the single number most worth tuning per site.
DEFAULT_HOST_RESERVE_GB = 2.5


def _mb_to_gb(mb: float) -> float:
    return mb / 1024.0


def encoder_requirement_gb(encoder_name: str) -> float:
    """Total system RAM a CPU host needs before this encoder is feasible.

    The measured peak, plus the measured variability of that peak, plus what
    the rest of the machine needs. Headroom is taken from what was observed
    rather than from a round number.
    """
    peak = MEASURED_PEAK_MB.get(encoder_name, MEASURED_PEAK_MB["resnet18"])
    reserve = DEFAULT_HOST_RESERVE_GB
    raw = os.environ.get("HOST_RESERVE_GB")
    if raw:
        try:
            reserve = float(raw)
        except ValueError:
            print(f"[gpu] WARNING: could not parse HOST_RESERVE_GB={raw!r}, "
                  f"using default {DEFAULT_HOST_RESERVE_GB}")
    return round(_mb_to_gb(peak + MEASURED_PEAK_VARIABILITY_MB) + reserve, 2)


def detect_system_ram_gb() -> Tuple[Optional[float], Optional[float]]:
    """(total, available) system RAM in GB, or (None, None) without psutil.

    Total is what the selection rule uses. Available is reported but not
    selected on, deliberately: it moves by gigabytes depending on what else
    is open, and a rule whose answer changes because a browser was launched
    is not a rule anyone can reason about or reproduce.
    """
    try:
        import psutil
    except ImportError:
        return None, None
    try:
        vm = psutil.virtual_memory()
        return round(vm.total / (1024 ** 3), 2), round(vm.available / (1024 ** 3), 2)
    except Exception as exc:  # pragma: no cover - defensive
        print(f"[gpu] system RAM detection failed: {exc}")
        return None, None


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


def encoder_name_for_host(vram_gb: Optional[float],
                          ram_gb: Optional[float]) -> Tuple[str, str]:
    """Choose the encoder from the machine actually present. Returns
    ``(encoder_name, reason)``.

    A GPU host keeps the VRAM rule unchanged. A CPU host is now decided on
    its own memory rather than defaulting, and the decision has two steps.

    FEASIBILITY. Can this machine hold the fit at all? Measured peaks plus
    the measured variability plus a reserve for the rest of the system. A
    host below the resnet18 requirement is told so, because the honest
    answer there is that the machine is marginal, not that a smaller encoder
    makes it comfortable.

    PREFERENCE, where both are feasible. resnet18, and the reason is this
    study's own result rather than caution. ResNet-50 cost +730.7 MB of peak
    memory and +122% per-epoch compute for an accuracy difference of +0.0140
    Dice whose interval contains zero. On a CPU host the compute cost is the
    one the operator feels. Chapter V puts it as: where the accuracy
    differences cannot be resolved at this sample size and the resource
    differences can, the resource differences should decide.

    So the rule reports that resnet50 is feasible where it is, and still
    selects resnet18 -- the operator can override, and the interface says
    both things. Selecting the costlier encoder automatically would
    contradict the study the application exists to run.
    """
    override = os.environ.get("ENCODER_OVERRIDE", "").strip().lower()
    if override in ("resnet18", "resnet50"):
        return override, f"ENCODER_OVERRIDE={override}"

    if vram_gb is not None:
        chosen = encoder_name_for_vram(vram_gb)
        return chosen, f"GPU with {vram_gb} GB VRAM"

    if ram_gb is None:
        return "resnet18", ("CPU host, system RAM unknown (psutil unavailable); "
                            "the smaller encoder is the safe answer")

    need18 = encoder_requirement_gb("resnet18")
    need50 = encoder_requirement_gb("resnet50")

    if ram_gb < need18:
        return "resnet18", (f"CPU host with {ram_gb} GB RAM, below the "
                            f"{need18} GB this encoder was measured to need - "
                            f"expect swapping")
    if ram_gb >= need50:
        return "resnet18", (f"CPU host with {ram_gb} GB RAM; resnet50 is also "
                            f"feasible here (needs {need50} GB) but costs "
                            f"+122% per epoch for an accuracy difference this "
                            f"study could not establish")
    return "resnet18", (f"CPU host with {ram_gb} GB RAM; resnet50 needs "
                        f"{need50} GB and would not fit")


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
    ram_total_gb: Optional[float] = None
    ram_available_gb: Optional[float] = None
    encoder_reason: str = ""
    resnet50_feasible: Optional[bool] = None
    host_marginal: bool = False

    def as_dict(self) -> dict:
        return {
            "gpu_vram_gb": self.vram_gb,
            "compute_mode": self.compute_mode,
            "encoder_name": self.encoder_name,
            "device": self.device,
            "detection_source": self.detection_source,
            "ram_total_gb": self.ram_total_gb,
            "ram_available_gb": self.ram_available_gb,
            "encoder_reason": self.encoder_reason,
            "resnet50_feasible": self.resnet50_feasible,
            "host_marginal": self.host_marginal,
        }


def resolve_gpu_info() -> GPUInfo:
    """Run full detection and return the resolved GPU/compute configuration."""
    vram_gb, source = detect_gpu_vram_gb()
    ram_total, ram_available = detect_system_ram_gb()
    encoder, reason = encoder_name_for_host(vram_gb, ram_total)

    feasible50 = None
    marginal = False
    if vram_gb is None and ram_total is not None:
        feasible50 = ram_total >= encoder_requirement_gb("resnet50")
        marginal = ram_total < encoder_requirement_gb("resnet18")

    info = GPUInfo(
        vram_gb=vram_gb,
        compute_mode=compute_mode_for_vram(vram_gb),
        encoder_name=encoder,
        device=resolve_device(),
        detection_source=source,
        ram_total_gb=ram_total,
        ram_available_gb=ram_available,
        encoder_reason=reason,
        resnet50_feasible=feasible50,
        host_marginal=marginal,
    )
    if ram_total is not None:
        print(f"[gpu] System RAM {ram_total} GB total, {ram_available} GB available")
    print(f"[gpu] GPU_VRAM_GB={info.vram_gb} COMPUTE_MODE={info.compute_mode} "
          f"ENCODER_NAME={info.encoder_name} DEVICE={info.device} SOURCE={info.detection_source}")
    print(f"[gpu] encoder chosen because: {reason}")
    return info
