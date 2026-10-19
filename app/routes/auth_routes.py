"""Sign-in / sign-out endpoints and the login page."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app import config as app_config
from app.auth import ROLE_LABELS, User, current_user, require_user, sign_in, sign_out

router = APIRouter(tags=["auth"])
templates = Jinja2Templates(directory=str(app_config.TEMPLATES_DIR))
templates.env.globals["asset_version"] = app_config.asset_version


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request, next: str = "/"):
    """Sign-in form. Redirects away if already signed in."""
    if current_user(request) is not None:
        return RedirectResponse(url=next or "/", status_code=303)
    return templates.TemplateResponse(
        request,
        "login.html",
        {"user": None, "next": next or "/", "error": None},
    )


@router.post("/login", response_class=HTMLResponse)
def login_submit(request: Request, username: str = Form(...), password: str = Form(...),
                  next: str = Form("/")):
    """Verify credentials and start a session.

    A failure says only "incorrect username or password" -- never which of the
    two was wrong, since that would let an attacker enumerate valid usernames.
    """
    store = request.app.state.user_store
    user = store.authenticate(username, password)
    if user is None:
        return templates.TemplateResponse(
            request,
            "login.html",
            {"user": None, "next": next, "error": "Incorrect username or password."},
            status_code=401,
        )

    sign_in(request, user)
    # Only same-site relative paths, so a crafted ?next= cannot bounce the
    # user to another host after a successful sign-in.
    target = next if next.startswith("/") and not next.startswith("//") else "/"
    return RedirectResponse(url=target, status_code=303)


@router.post("/logout")
def logout(request: Request):
    sign_out(request)
    return RedirectResponse(url="/login", status_code=303)


@router.get("/logout")
def logout_get(request: Request):
    sign_out(request)
    return RedirectResponse(url="/login", status_code=303)


@router.get("/api/me")
def whoami(user: User = Depends(require_user)) -> dict:
    """Who am I and what may I do -- used by the front end to shape the UI."""
    return {
        **user.as_dict(),
        "permissions": {
            "train": user.is_admin,
            "promote": user.is_admin,
            "override_compute": user.is_admin,
            "upload": True,
            "predict": True,
        },
        "role_label": ROLE_LABELS.get(user.role, user.role),
    }
