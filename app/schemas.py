"""Pydantic request/response models for the JSON API."""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class GPUInfoResponse(BaseModel):
    gpu_vram_gb: Optional[float] = Field(None, description="Detected/overridden VRAM in GB, null if CPU-only")
    compute_mode: str = Field(..., description='"2D" | "2.5D" | "3D"')
    encoder_name: str = Field(..., description='"resnet18" | "resnet50"')
    device: str = Field(..., description='"cuda" | "cpu"')
    img_size: int
    channels: int
    batch_size: int
    accum_steps: int
    k_slices: int
    encoder_warning: Optional[str] = Field(
        None, description="Set when the selected encoder likely exceeds available VRAM")
    detection_source: str = Field(..., description="How VRAM was determined: env | torch | nvidia-smi | none")


class OverrideRequest(BaseModel):
    """Runtime override of the auto-selected compute mode / encoder.

    Applies to the running process only (not persisted). Use the env vars
    documented in app/config.py for a permanent change.
    """
    compute_mode: Optional[str] = Field(None, description='"2D" | "2.5D" | "3D"')
    encoder_name: Optional[str] = Field(None, description='"resnet18" | "resnet50"')
    reset: bool = Field(False, description="Discard overrides and re-run auto-detection")


class UploadResponse(BaseModel):
    volume_id: str
    display_name: str
    num_slices: int
    height: int
    width: int
    uploaded_at: str


class TrainRequest(BaseModel):
    model_name: str = Field("oct_unet", description="Checkpoints land in models/{model_name}/{version}/")
    epochs: int = Field(5, ge=1, le=500)
    data_root: Optional[str] = Field(
        None, description="Dataset root with images/ and masks/ subdirs; defaults to sample_data/")
    compute_mode: Optional[str] = Field(None, description="Override for this job only")
    encoder_name: Optional[str] = Field(None, description="Override for this job only")
    batch_size: Optional[int] = Field(None, ge=1)
    accum_steps: Optional[int] = Field(None, ge=1)
    learning_rate: Optional[float] = Field(None, gt=0)
    num_classes: Optional[int] = Field(
        None, ge=1, le=16,
        description="Segmentation head width for this job; defaults to the app config (4 for RETOUCH)")
    seed: int = Field(42, description="Split/shuffle seed; recorded in checkpoint metadata")
    pretrained: bool = Field(True, description="Load ImageNet weights into the encoder")


class TrainResponse(BaseModel):
    job_id: str
    status: str
    model_name: str
    compute_mode: str
    encoder_name: str


class JobStatusResponse(BaseModel):
    job_id: str
    status: str
    compute_mode: str
    encoder_name: str
    model_name: str
    version: str
    epoch: int
    total_epochs: int
    loss: Optional[float] = None
    dice: Optional[float] = None  # primary: lesion-wise macro Dice
    dice_per_class: Optional[dict] = None
    message: str
    created_at: str
    updated_at: str


class PredictRequest(BaseModel):
    volume_id: str = Field(..., description="Uploaded volume id, or a sample_data volume name")
    model_name: str = Field("oct_unet")
    version: str = Field("promoted", description='"promoted" | "latest" | an explicit version like "v3"')
    generate_report: bool = Field(True, description="Also render a PDF report for this volume")


class PredictResponse(BaseModel):
    volume_name: str
    num_slices: int
    lesion_slice_count: int
    total_lesion_volume_px: int
    mean_lesion_area_px: float
    max_lesion_area_px: int
    class_stats: dict = {}   # per-compartment volume/area statistics
    assessment: Optional[dict] = None  # derived volume-level finding; not a diagnosis
    # Whether this model was ever trained on this volume. The PDF report has
    # said so since the Gate 4 work; the API dropped it, so a reader on screen
    # saw less governance information than one who downloaded the PDF.
    training_exposure: Optional[dict] = None
    # The grid the areas were counted on. Pixel counts are comparable only
    # across scans sharing these dimensions, so the dimensions travel with
    # the numbers rather than being assumed.
    measured_at: Optional[str] = None
    slice_width: Optional[int] = None
    slice_height: Optional[int] = None
    num_classes: int = 1
    class_names: list[str] = []
    model_name: str
    version: str
    compute_mode: str
    encoder_name: str
    overlay_urls: List[str] = []
    report_url: Optional[str] = None


class ModelVersionInfo(BaseModel):
    version: str
    compute_mode: str
    encoder_name: str
    epoch: int
    val_dice: Optional[float] = None
    promoted: bool
    created_at: Optional[str] = None


class ModelStatusResponse(BaseModel):
    models: dict = Field(..., description="model_name -> {versions: [...], promoted: version|null}")


class PromoteRequest(BaseModel):
    model_name: str
    version: str = Field(..., description='Version to promote, e.g. "v2"')


class PromoteResponse(BaseModel):
    model_name: str
    promoted_version: str
    message: str


class HealthResponse(BaseModel):
    status: str
    device: str
    compute_mode: str
    encoder_name: str
    gpu_vram_gb: Optional[float] = None
    torch_available: bool
    version: str
