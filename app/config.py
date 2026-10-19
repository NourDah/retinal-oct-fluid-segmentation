"""Central configuration.

Resolves GPU info once at import time and derives training/inference
settings (image size, channel count, batch size, gradient-accumulation
steps) from the detected ``COMPUTE_MODE`` and ``GPU_VRAM_GB``.

Everything here can be overridden via environment variables:
    GPU_VRAM_GB           - force a specific VRAM value (GB), skips detection
    ENCODER_OVERRIDE       - "resnet18" | "resnet50", skips VRAM threshold
    RESNET50_MIN_VRAM_GB   - VRAM (GB) threshold at which resnet50 is chosen
                              over resnet18 (default 6.0)
    K_SLICES                - half-window size for 2.5D stacking; the model
                              sees 2*K+1 slices as input channels (default 3)
    IMG_SIZE_OVERRIDE       - force a specific square image size (pixels)
    BATCH_SIZE_OVERRIDE     - force a specific batch size
    ACCUM_STEPS_OVERRIDE    - force a specific gradient-accumulation step count
    NUM_CLASSES             - segmentation head width (default 4: background,
                              IRF, SRF, PED -- the RETOUCH taxonomy)
"""
from __future__ import annotations

import os
from pathlib import Path

from app.gpu import resolve_gpu_info
from training.labels import class_names

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOADS_DIR = BASE_DIR / "uploads"
MODELS_DIR = BASE_DIR / "models"
SAMPLE_DATA_DIR = BASE_DIR / "sample_data"
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"

def asset_version() -> str:
    """A cache key for the stylesheet and scripts, from their mtimes.

    Browsers cache /static aggressively, and during interface work that
    means an edit can appear to have done nothing. Keying the URL on the
    newest mtime means a changed file is always fetched and an unchanged
    one is still served from cache.
    """
    newest = 0.0
    for pattern in ("css/*.css", "js/*.js"):
        for path in STATIC_DIR.glob(pattern):
            newest = max(newest, path.stat().st_mtime)
    return str(int(newest))

REPORTS_DIR = BASE_DIR / "uploads" / "_reports"
# Password hashes live here, so it is gitignored. See app/auth.py.
USERS_FILE = BASE_DIR / "users.json"

for d in (UPLOADS_DIR, MODELS_DIR, SAMPLE_DATA_DIR, REPORTS_DIR):
    d.mkdir(parents=True, exist_ok=True)

# Resolved once at process startup. app/main.py also stores this on
# app.state so it can be refreshed/overridden per-request from the UI.
GPU_INFO = resolve_gpu_info()

GPU_VRAM_GB = GPU_INFO.vram_gb
COMPUTE_MODE = GPU_INFO.compute_mode
ENCODER_NAME = GPU_INFO.encoder_name
DEVICE = GPU_INFO.device
DETECTION_SOURCE = GPU_INFO.detection_source

# Half-window for 2.5D slice stacking: model input channels = 2*K_SLICES + 1
K_SLICES = int(os.environ.get("K_SLICES", "3"))

ALLOWED_UPLOAD_EXTENSIONS = {
    ".dcm", ".dicom", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".npy", ".zip",
}
MAX_UPLOAD_SIZE_BYTES = 2 * 1024 * 1024 * 1024  # 2 GB


def _int_override(env_name: str, default: int) -> int:
    raw = os.environ.get(env_name)
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        print(f"[config] WARNING: could not parse {env_name}={raw!r} as int, using default {default}")
        return default


def _derive_training_settings(compute_mode: str, vram_gb):
    """Pick IMG_SIZE / CHANNELS / BATCH_SIZE / ACCUM_STEPS for the given mode.

    These are conservative defaults tuned to fit comfortably in the VRAM
    tier that produced each COMPUTE_MODE. They are starting points for a
    thesis-scale demo app, not the result of exhaustive tuning -- override
    freely via the *_OVERRIDE env vars for real experiments.
    """
    if compute_mode == "2D":
        img_size, channels, batch_size, accum_steps = 256, 1, 8, 2
        if vram_gb is None:  # CPU-only: keep things small and fast
            img_size, batch_size = 128, 4
    elif compute_mode == "2.5D":
        img_size, channels, batch_size, accum_steps = 320, 2 * K_SLICES + 1, 6, 2
        if vram_gb is not None and vram_gb >= 8:
            batch_size = 10
    else:  # "3D"
        img_size, channels, batch_size, accum_steps = 128, 1, 2, 4
        if vram_gb is not None and vram_gb >= 16:
            batch_size = 4

    return img_size, channels, batch_size, accum_steps


_img_size, _channels, _batch_size, _accum_steps = _derive_training_settings(COMPUTE_MODE, GPU_VRAM_GB)

IMG_SIZE = _int_override("IMG_SIZE_OVERRIDE", _img_size)
CHANNELS = _channels  # channel count is structural (depends on 2D vs 2.5D), not free to override
BATCH_SIZE = _int_override("BATCH_SIZE_OVERRIDE", _batch_size)
ACCUM_STEPS = _int_override("ACCUM_STEPS_OVERRIDE", _accum_steps)

# Output head width. Default 4 = RETOUCH (background + IRF + SRF + PED);
# see training/labels.py. NUM_CLASSES=1 selects the legacy binary
# sigmoid head, which cannot distinguish the three fluid compartments and
# is kept only so pre-migration checkpoints remain loadable.
NUM_CLASSES = _int_override("NUM_CLASSES", 4)
CLASS_NAMES = class_names(NUM_CLASSES)
# Adam learning rate. 1e-3, as declared in the Phase 1 protocol's frozen
# training implementation. This file said 1e-4 until Amendment 1 (13 October
# 2026) -- the protocol carried both values, 1e-4 in its scope table and 1e-3
# in the later frozen-implementation section, and the two experiments
# disagreed accordingly: the cross-validation sweep read this constant while
# scripts/leakage_experiment.py hard-defaulted to 1e-3. The frozen section
# wins because it is the later and more specific declaration, and because the
# convergence diagnostic the amended epoch budget rests on was measured at
# 1e-3; adopting 1e-4 would have left that budget resting on evidence from a
# learning rate no longer in use. See docs/protocol_amendments.md.
LEARNING_RATE = float(os.environ.get("LEARNING_RATE", "1e-3"))

print(f"[config] COMPUTE_MODE={COMPUTE_MODE} ENCODER_NAME={ENCODER_NAME} "
      f"IMG_SIZE={IMG_SIZE} CHANNELS={CHANNELS} BATCH_SIZE={BATCH_SIZE} "
      f"ACCUM_STEPS={ACCUM_STEPS} K_SLICES={K_SLICES} DEVICE={DEVICE} "
      f"NUM_CLASSES={NUM_CLASSES} ({'/'.join(CLASS_NAMES)})")


def apply_runtime_override(compute_mode: str | None = None, encoder_name: str | None = None,
                            reset: bool = False) -> dict:
    """Change COMPUTE_MODE / ENCODER_NAME for the running process.

    Backs the UI's "switch mode / pick encoder" buttons, which exist so a
    given machine can be used to test all three pipelines regardless of what
    auto-detection chose. Overrides are process-local and are lost on
    restart -- set the env vars documented at the top of this module for a
    permanent change.

    Derived settings (IMG_SIZE, CHANNELS, BATCH_SIZE, ACCUM_STEPS) are
    recomputed to stay consistent with the new mode.
    """
    global COMPUTE_MODE, ENCODER_NAME, IMG_SIZE, CHANNELS, BATCH_SIZE, ACCUM_STEPS

    if reset:
        info = resolve_gpu_info()
        COMPUTE_MODE, ENCODER_NAME = info.compute_mode, info.encoder_name
    else:
        if compute_mode is not None:
            if compute_mode not in ("2D", "2.5D", "3D"):
                raise ValueError(f"Invalid compute_mode {compute_mode!r}; expected '2D', '2.5D', or '3D'")
            COMPUTE_MODE = compute_mode
        if encoder_name is not None:
            if encoder_name not in ("resnet18", "resnet50"):
                raise ValueError(f"Invalid encoder_name {encoder_name!r}; expected 'resnet18' or 'resnet50'")
            ENCODER_NAME = encoder_name

    img_size, channels, batch_size, accum_steps = _derive_training_settings(COMPUTE_MODE, GPU_VRAM_GB)
    IMG_SIZE = _int_override("IMG_SIZE_OVERRIDE", img_size)
    CHANNELS = channels
    BATCH_SIZE = _int_override("BATCH_SIZE_OVERRIDE", batch_size)
    ACCUM_STEPS = _int_override("ACCUM_STEPS_OVERRIDE", accum_steps)

    print(f"[config] runtime override applied: COMPUTE_MODE={COMPUTE_MODE} ENCODER_NAME={ENCODER_NAME} "
          f"IMG_SIZE={IMG_SIZE} CHANNELS={CHANNELS} BATCH_SIZE={BATCH_SIZE} ACCUM_STEPS={ACCUM_STEPS}")
    return current_settings()


def current_settings() -> dict:
    """Snapshot of the live configuration, used by the /api/gpu-info endpoint and UI."""
    from app.gpu import encoder_likely_exceeds_vram

    warning = None
    if encoder_likely_exceeds_vram(ENCODER_NAME, GPU_VRAM_GB):
        if GPU_VRAM_GB is None:
            warning = (f"No GPU detected -- {ENCODER_NAME} will run on CPU and may be very slow. "
                       f"resnet18 is recommended for CPU-only machines.")
        else:
            warning = (f"{ENCODER_NAME} may exceed the detected {GPU_VRAM_GB} GB of VRAM at "
                       f"batch size {BATCH_SIZE}. Consider resnet18, a smaller batch size, "
                       f"or more gradient-accumulation steps if you hit OOM.")

    return {
        "gpu_vram_gb": GPU_VRAM_GB,
        "compute_mode": COMPUTE_MODE,
        "encoder_name": ENCODER_NAME,
        "device": DEVICE,
        "img_size": IMG_SIZE,
        "channels": CHANNELS,
        "batch_size": BATCH_SIZE,
        "accum_steps": ACCUM_STEPS,
        "k_slices": K_SLICES,
        "num_classes": NUM_CLASSES,
        "class_names": CLASS_NAMES,
        "encoder_warning": warning,
        "detection_source": DETECTION_SOURCE,
        # Host memory, and why the encoder is the one it is. On a CPU host
        # this is what the selection rule actually read; before it existed,
        # every CPU machine got the same answer regardless of its capacity.
        "ram_total_gb": GPU_INFO.ram_total_gb,
        "ram_available_gb": GPU_INFO.ram_available_gb,
        "encoder_reason": GPU_INFO.encoder_reason,
        "resnet50_feasible": GPU_INFO.resnet50_feasible,
        "host_marginal": GPU_INFO.host_marginal,
    }
