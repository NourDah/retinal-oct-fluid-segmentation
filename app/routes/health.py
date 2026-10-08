"""Health check and GPU/compute-configuration endpoints."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Depends

from app import config as app_config
from app.schemas import GPUInfoResponse, HealthResponse, OverrideRequest

from app.auth import ROLE_ADMIN, User, require_role, require_user

router = APIRouter(tags=["system"])

APP_VERSION = "1.0.0"


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Liveness probe plus a summary of the active compute configuration."""
    try:
        import torch  # noqa: F401
        torch_available = True
    except ImportError:
        torch_available = False

    return HealthResponse(
        status="ok",
        device=app_config.DEVICE,
        compute_mode=app_config.COMPUTE_MODE,
        encoder_name=app_config.ENCODER_NAME,
        gpu_vram_gb=app_config.GPU_VRAM_GB,
        torch_available=torch_available,
        version=APP_VERSION,
    )


@router.get("/api/gpu-info", response_model=GPUInfoResponse)
def gpu_info() -> GPUInfoResponse:
    """Full detected/derived configuration, consumed by the dashboard UI."""
    return GPUInfoResponse(**app_config.current_settings())


@router.post("/api/gpu-info/override", response_model=GPUInfoResponse)
def override_config(payload: OverrideRequest,
                     user: User = Depends(require_role(ROLE_ADMIN))) -> GPUInfoResponse:
    """Override COMPUTE_MODE / ENCODER_NAME at runtime (process-local).

    Used by the dashboard's manual mode/encoder buttons so all three
    pipelines can be exercised on one machine. Send `{"reset": true}` to
    return to auto-detected values.
    """
    try:
        settings = app_config.apply_runtime_override(
            compute_mode=payload.compute_mode,
            encoder_name=payload.encoder_name,
            reset=payload.reset,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return GPUInfoResponse(**settings)
