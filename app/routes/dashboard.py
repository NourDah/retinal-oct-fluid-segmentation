"""Server-rendered dashboard pages (Jinja2 + Bootstrap 5)."""
from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app import config as app_config
from app.auth import current_user
from app.registry import model_status
from app.storage import list_uploads
from training.jobs import job_registry

router = APIRouter(tags=["ui"])
templates = Jinja2Templates(directory=str(app_config.TEMPLATES_DIR))
templates.env.globals["asset_version"] = app_config.asset_version


@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    """Main dashboard.

    Clinicians see device info, uploads and models. The training panel, the
    compute-mode overrides and the promote buttons render only for admins --
    but that is presentation only; the endpoints behind them are guarded
    independently in their own routers.
    """
    user = current_user(request)
    if user is None:
        return RedirectResponse(url="/login?next=/", status_code=303)

    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {
            "settings": app_config.current_settings(),
            "uploads": list_uploads(),
            "jobs": job_registry.list() if user.is_admin else [],
            "models": model_status(),
            "user": user.as_dict(),
        },
    )


@router.get("/settings", response_class=HTMLResponse)
def settings(request: Request):
    """Settings: the compute configuration, on a page of its own.

    It used to be a card at the top of both the dashboard and the reports
    page. Two copies of one control is one copy too many: the override is
    process-wide, so a reader seeing the same buttons twice had to work out
    whether they were the same buttons. They were.
    """
    user = current_user(request)
    if user is None:
        return RedirectResponse(url="/login?next=/settings", status_code=303)

    return templates.TemplateResponse(
        request,
        "settings.html",
        {
            "settings": app_config.current_settings(),
            "user": user.as_dict(),
        },
    )


@router.get("/reports", response_class=HTMLResponse)
def reports(request: Request):
    """Inference + clinical reporting page. Available to every signed-in user."""
    user = current_user(request)
    if user is None:
        return RedirectResponse(url="/login?next=/reports", status_code=303)

    return templates.TemplateResponse(
        request,
        "reports.html",
        {
            "settings": app_config.current_settings(),
            "uploads": list_uploads(),
            "models": model_status(),
            "user": user.as_dict(),
        },
    )
