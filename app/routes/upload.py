"""Volume upload endpoints."""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, Depends

from app.schemas import UploadResponse
from app.storage import delete_upload, list_uploads, save_upload

from app.auth import User, require_user

router = APIRouter(tags=["uploads"])


@router.post("/upload", response_model=UploadResponse)
async def upload_volume(
    files: List[UploadFile] = File(..., description="DICOM series, image stack, .npy, or a .zip bundle"),
    display_name: Optional[str] = Form(None),
    user: User = Depends(require_user),
) -> UploadResponse:
    """Ingest an OCT volume and normalize it into a PNG slice stack.

    Accepts a whole DICOM series (multiple files), a single multi-frame
    DICOM, a stack of PNG/JPG/TIFF B-scans, a .npy volume, or a .zip
    containing any of those.
    """
    try:
        metadata = await save_upload(files, display_name=display_name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to ingest volume: {exc}")
    return UploadResponse(**{k: metadata[k] for k in UploadResponse.model_fields})


@router.get("/api/uploads")
def get_uploads(user: User = Depends(require_user)) -> dict:
    """List all ingested volumes, newest first."""
    return {"uploads": list_uploads()}


@router.delete("/api/uploads/{volume_id}")
def remove_upload(volume_id: str, user: User = Depends(require_user)) -> dict:
    try:
        delete_upload(volume_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return {"deleted": volume_id}
