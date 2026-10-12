"""Inference and clinical-report endpoints."""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import FileResponse

from app import config as app_config
from app.schemas import PredictRequest, PredictResponse
from training.inference import load_checkpoint, predict_volume
from utils.report_pdf import generate_pdf_report

from app.auth import User, require_user

router = APIRouter(tags=["inference"])


def _validate_volume_id(volume_id: str) -> str:
    """Reject anything that could escape the uploads/sample_data directories.

    `volume_id` is used as a path component both when locating the volume
    and when naming its report directory, so it must stay a plain name.
    """
    if not volume_id or "/" in volume_id or "\\" in volume_id or ".." in volume_id \
            or Path(volume_id).name != volume_id:
        raise HTTPException(status_code=400, detail=f"Invalid volume id: {volume_id!r}")
    return volume_id


def _resolve_volume_images_dir(volume_id: str) -> Path:
    """Locate a volume's normalized PNG slice directory.

    Looks in uploads/ first, then sample_data/ so demo volumes can be
    predicted straight after generating the synthetic dataset.
    """
    _validate_volume_id(volume_id)
    upload_dir = app_config.UPLOADS_DIR / volume_id / "images"
    if upload_dir.is_dir():
        return upload_dir

    sample_dir = app_config.SAMPLE_DATA_DIR / "images" / volume_id
    if sample_dir.is_dir():
        return sample_dir

    raise FileNotFoundError(f"No volume found with id/name '{volume_id}'")


@router.post("/predict", response_model=PredictResponse)
def predict(payload: PredictRequest,
             user: User = Depends(require_user)) -> PredictResponse:
    """Run segmentation over every slice of a volume and aggregate results.

    Produces per-slice mask overlays, per-volume lesion area/volume
    statistics, and (optionally) a one-page PDF report.
    """
    try:
        images_dir = _resolve_volume_images_dir(payload.volume_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    try:
        loaded = load_checkpoint(payload.model_name, payload.version)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to load model: {exc}")

    try:
        summary = predict_volume(loaded, images_dir, volume_name=payload.volume_id)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Inference failed: {exc}")

    overlay_dir = Path(summary["overlay_dir"])
    overlay_names = sorted(p.name for p in overlay_dir.glob("slice_*.png"))
    overlay_urls = [f"/api/overlays/{overlay_dir.parent.name}/{name}" for name in overlay_names]

    report_url = None
    if payload.generate_report and overlay_names:
        try:
            first_slice = sorted(images_dir.glob("slice_*.png"))[0]
            representative = _most_salient_overlay(overlay_dir, overlay_names)
            report_path = overlay_dir.parent / "report.pdf"
            generate_pdf_report(
                image_path=first_slice,
                overlay_path=overlay_dir / representative,
                summary=summary,
                output_path=report_path,
            )
            report_url = f"/api/reports/{overlay_dir.parent.name}"
        except Exception as exc:
            print(f"[predict] report generation failed: {exc}")

    return PredictResponse(
        volume_name=summary["volume_name"],
        num_slices=summary["num_slices"],
        lesion_slice_count=summary["lesion_slice_count"],
        total_lesion_volume_px=summary["total_lesion_volume_px"],
        mean_lesion_area_px=summary["mean_lesion_area_px"],
        max_lesion_area_px=summary["max_lesion_area_px"],
        class_stats=summary.get("class_stats", {}),
        assessment=summary.get("assessment"),
        training_exposure=summary.get("training_exposure"),
        measured_at=summary.get("measured_at"),
        slice_width=summary.get("slice_width"),
        slice_height=summary.get("slice_height"),
        num_classes=summary.get("num_classes", 1),
        class_names=summary.get("class_names", []),
        model_name=summary["model_name"],
        version=summary["version"],
        compute_mode=summary["compute_mode"],
        encoder_name=summary["encoder_name"],
        overlay_urls=overlay_urls,
        report_url=report_url,
    )


def _most_salient_overlay(overlay_dir: Path, overlay_names: list[str]) -> str:
    """Pick the overlay to feature in the report: the middle slice, which is
    the most representative single B-scan for a typical OCT volume.
    """
    return overlay_names[len(overlay_names) // 2]


@router.get("/api/overlays/{volume_name}/{slice_name}")
def get_overlay(volume_name: str, slice_name: str,
                 user: User = Depends(require_user)):
    """Serve a generated overlay PNG."""
    if "/" in volume_name or "\\" in volume_name or ".." in volume_name:
        raise HTTPException(status_code=400, detail="Invalid volume name")
    if not slice_name.startswith("slice_") or not slice_name.endswith(".png"):
        raise HTTPException(status_code=400, detail="Invalid slice name")

    path = app_config.REPORTS_DIR / volume_name / "overlays" / slice_name
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Overlay not found")
    return FileResponse(path, media_type="image/png")


@router.get("/api/reports/{volume_name}")
def get_report(volume_name: str, user: User = Depends(require_user)):
    """Download the generated PDF report for a volume."""
    if "/" in volume_name or "\\" in volume_name or ".." in volume_name:
        raise HTTPException(status_code=400, detail="Invalid volume name")

    path = app_config.REPORTS_DIR / volume_name / "report.pdf"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Report not found")
    return FileResponse(path, media_type="application/pdf", filename=f"{volume_name}_report.pdf")


@router.get("/api/slices/{volume_id}/{slice_name}")
def get_slice(volume_id: str, slice_name: str,
               user: User = Depends(require_user)):
    """Serve an original (pre-inference) slice PNG, for side-by-side display."""
    if not slice_name.startswith("slice_") or not slice_name.endswith(".png"):
        raise HTTPException(status_code=400, detail="Invalid slice name")
    try:
        images_dir = _resolve_volume_images_dir(volume_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    path = images_dir / slice_name
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Slice not found")
    return FileResponse(path, media_type="image/png")
