"""Model registry endpoints: status and promotion."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Depends

from app.registry import model_status, promote_version
from app.schemas import ModelStatusResponse, PromoteRequest, PromoteResponse

from app.auth import ROLE_ADMIN, User, require_role, require_user

router = APIRouter(tags=["models"])


@router.get("/model/status", response_model=ModelStatusResponse)
def get_model_status(user: User = Depends(require_user)) -> ModelStatusResponse:
    """List every trained model, its versions, and which version is promoted."""
    return ModelStatusResponse(models=model_status())


@router.post("/model/promote", response_model=PromoteResponse)
def promote(payload: PromoteRequest,
             user: User = Depends(require_role(ROLE_ADMIN))) -> PromoteResponse:
    """Promote a version so `/predict` with version="promoted" serves it.

    Admin only: promotion decides which model is served to clinicians.
    """
    if "/" in payload.model_name or "\\" in payload.model_name or ".." in payload.model_name:
        raise HTTPException(status_code=400, detail="Invalid model name")
    try:
        promote_version(payload.model_name, payload.version)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return PromoteResponse(
        model_name=payload.model_name,
        promoted_version=payload.version,
        message=f"{payload.model_name}/{payload.version} is now the promoted version",
    )
