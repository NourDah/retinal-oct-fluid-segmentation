"""FastAPI application entry point.

Run natively (no Docker):
    uvicorn app.main:app --reload --port 8000

GPU detection runs at import time (app/config.py) and the resolved values
are also mirrored onto `app.state` in the lifespan handler so they are
reachable from any request via `request.app.state`.
"""
from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app import config as app_config
from app.auth import UserStore, resolve_session_secret
from app.routes import auth_routes, dashboard, health, model, predict, train, upload


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Print the detected GPU configuration and publish it on app.state."""
    settings = app_config.current_settings()
    app.state.gpu_vram_gb = settings["gpu_vram_gb"]
    app.state.compute_mode = settings["compute_mode"]
    app.state.encoder_name = settings["encoder_name"]
    app.state.device = settings["device"]
    app.state.settings = settings
    app.state.user_store = UserStore(app_config.USERS_FILE)

    print("=" * 68)
    print(" OCT Segmentation Platform -- startup configuration")
    print("-" * 68)
    print(f"  GPU_VRAM_GB   : {settings['gpu_vram_gb']} "
          f"(source: {settings['detection_source']})")
    print(f"  COMPUTE_MODE  : {settings['compute_mode']}")
    print(f"  ENCODER_NAME  : {settings['encoder_name']}")
    print(f"  DEVICE        : {settings['device']}")
    print(f"  IMG_SIZE      : {settings['img_size']}   CHANNELS: {settings['channels']}")
    print(f"  BATCH_SIZE    : {settings['batch_size']}   ACCUM_STEPS: {settings['accum_steps']}")
    if settings["encoder_warning"]:
        print(f"  WARNING       : {settings['encoder_warning']}")

    users = app.state.user_store
    if not users.exists():
        print("  USERS         : none -- create the first administrator with")
        print("                  python scripts/manage_users.py add admin --role admin")
    else:
        listing = users.list_users()
        admins = sum(1 for u in listing if u.is_admin)
        print(f"  USERS         : {len(listing)} ({admins} admin)")
    print("=" * 68)

    yield


app = FastAPI(
    title="OCT Segmentation Platform",
    description=(
        "OCT volume ingestion, model training/inference, and clinical reporting "
        "with automatic encoder selection based on available GPU VRAM."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# Signed session cookies. https_only stays False so the app works over
# plain HTTP on localhost; set SESSION_HTTPS_ONLY=1 behind TLS.
app.add_middleware(
    SessionMiddleware,
    secret_key=resolve_session_secret(),
    session_cookie="oct_session",
    same_site="lax",
    https_only=os.environ.get("SESSION_HTTPS_ONLY", "") == "1",
    max_age=8 * 60 * 60,  # one working day
)

app.mount("/static", StaticFiles(directory=str(app_config.STATIC_DIR)), name="static")

app.include_router(auth_routes.router)
app.include_router(health.router)
app.include_router(upload.router)
app.include_router(train.router)
app.include_router(predict.router)
app.include_router(model.router)
app.include_router(dashboard.router)
