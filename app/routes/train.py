"""Training job endpoints.

Jobs run via FastAPI BackgroundTasks by default. If Celery is installed
*and* a broker is reachable, jobs are dispatched to Celery instead -- see
`app/celery_app.py`. Progress is polled from GET /api/jobs.
"""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from app import config as app_config
from app.auth import ROLE_ADMIN, User, require_role, require_user
from app.schemas import JobStatusResponse, TrainRequest, TrainResponse
from training.datasets import observed_label_set
from training.jobs import job_registry
from training.train_loop import train_model

router = APIRouter(tags=["training"])


def _resolve_data_root(data_root: str | None) -> Path:
    """Resolve the dataset root, defaulting to the synthetic demo data.

    The path must stay inside the project directory -- user-supplied paths
    are not allowed to escape it.
    """
    if not data_root:
        return app_config.SAMPLE_DATA_DIR

    candidate = (app_config.BASE_DIR / data_root).resolve() if not Path(data_root).is_absolute() \
        else Path(data_root).resolve()
    if not str(candidate).startswith(str(app_config.BASE_DIR.resolve())):
        raise ValueError("data_root must be inside the project directory")
    if not (candidate / "images").is_dir():
        raise ValueError(f"'{data_root}' does not contain an images/ subdirectory")
    return candidate


@router.post("/train", response_model=TrainResponse)
def start_training(payload: TrainRequest, background_tasks: BackgroundTasks,
                    user: User = Depends(require_role(ROLE_ADMIN))) -> TrainResponse:
    """Kick off a training run in the background and return its job id.

    Admin only. Training decides which model can later be promoted to treat
    patients, so it is a governance action rather than a clinical one --
    and it is enforced here, not merely hidden in the dashboard template.
    """
    try:
        data_root = _resolve_data_root(payload.data_root)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    compute_mode = payload.compute_mode or app_config.COMPUTE_MODE
    encoder_name = payload.encoder_name or app_config.ENCODER_NAME
    if compute_mode not in ("2D", "2.5D", "3D"):
        raise HTTPException(status_code=400, detail=f"Invalid compute_mode: {compute_mode}")
    if encoder_name not in ("resnet18", "resnet50"):
        raise HTTPException(status_code=400, detail=f"Invalid encoder_name: {encoder_name}")

    # Head width must be able to represent the labels the data actually
    # contains. The form used to send nothing here, so the request fell back
    # to the app config -- 4 classes -- whatever the dataset held. On Duke,
    # which is background and IRF only, that produced a model whose SRF and
    # PED channels were trained on nothing but zeros, and whose head width did
    # not match the one the protocol freezes. Nothing failed; the run just
    # answered a different question.
    num_classes = payload.num_classes or app_config.NUM_CLASSES
    observed = observed_label_set(data_root)
    if observed["masks_read"] and num_classes <= observed["max_label"]:
        raise HTTPException(
            status_code=400,
            detail=(f"A {num_classes}-class head cannot represent this dataset: "
                     f"its masks contain class index {observed['max_label']}. "
                     f"Use at least {observed['min_num_classes']} classes."))

    # A head wider than the data needs is not an error -- it is how a 4-class
    # RETOUCH model is trained on a cohort that happens to lack PED -- but it
    # trains dead channels, so it is said out loud rather than left for the
    # operator to discover in the metrics.
    warning = ""
    if observed["complete"] and num_classes > observed["min_num_classes"]:
        dead = num_classes - observed["min_num_classes"]
        warning = (f" Note: {num_classes}-class head on data containing only "
                    f"{observed['min_num_classes']} classes "
                    f"({observed['labels']}); {dead} output "
                    f"channel{'s' if dead > 1 else ''} will train on empty masks.")

    job = job_registry.create(
        compute_mode=compute_mode,
        encoder_name=encoder_name,
        model_name=payload.model_name,
        total_epochs=payload.epochs,
        message="Queued." + warning,
    )

    kwargs = dict(
        job_id=job.job_id,
        model_name=payload.model_name,
        data_root=data_root,
        epochs=payload.epochs,
        compute_mode=compute_mode,
        encoder_name=encoder_name,
        batch_size=payload.batch_size,
        accum_steps=payload.accum_steps,
        learning_rate=payload.learning_rate,
        num_classes=num_classes,
        seed=payload.seed,
        pretrained=payload.pretrained,
    )

    dispatched = _try_dispatch_celery(kwargs)
    if not dispatched:
        background_tasks.add_task(train_model, **kwargs)

    return TrainResponse(
        job_id=job.job_id,
        status=job.status,
        model_name=payload.model_name,
        compute_mode=compute_mode,
        encoder_name=encoder_name,
    )


def _try_dispatch_celery(kwargs: dict) -> bool:
    """Send the job to Celery if it is installed and a broker is reachable.

    Returns False (so the caller falls back to BackgroundTasks) whenever
    Celery is unavailable -- keeping the app runnable with no broker.
    """
    try:
        from app.celery_app import train_task, celery_available
    except ImportError:
        return False

    if not celery_available():
        return False
    try:
        payload = {**kwargs, "data_root": str(kwargs["data_root"])}
        train_task.delay(**payload)
        return True
    except Exception as exc:
        print(f"[train] Celery dispatch failed ({exc}); falling back to BackgroundTasks")
        return False


@router.get("/api/jobs")
def list_jobs(user: User = Depends(require_user)) -> dict:
    """All training jobs in this process, newest first."""
    return {"jobs": job_registry.list()}


@router.get("/api/jobs/{job_id}", response_model=JobStatusResponse)
def get_job(job_id: str, user: User = Depends(require_user)) -> JobStatusResponse:
    job = job_registry.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Unknown job_id: {job_id}")
    return JobStatusResponse(**job.as_dict())


@router.get("/api/dataset-info")
def dataset_info(data_root: str | None = None,
                  user: User = Depends(require_user)) -> dict:
    """What a dataset's masks actually contain, for the training form.

    Lets the operator see the head width the data calls for before starting a
    run, rather than finding out afterwards from a metrics table with two
    permanently empty columns.
    """
    try:
        root = _resolve_data_root(data_root)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    observed = observed_label_set(root)
    return {
        "data_root": str(root.relative_to(app_config.BASE_DIR))
        if str(root).startswith(str(app_config.BASE_DIR)) else str(root),
        "labels": observed["labels"],
        "recommended_num_classes": observed["min_num_classes"],
        "masks_read": observed["masks_read"],
        "complete": observed["complete"],
        "configured_num_classes": app_config.NUM_CLASSES,
    }
