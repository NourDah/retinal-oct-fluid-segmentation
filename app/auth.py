"""Authentication and role-based access control.

ROLES
-----
``admin``      Full access: training, model promotion, compute-configuration
               overrides, uploads, inference, reports.
``clinician``  Optometrist / ophthalmologist. Uploads a scan, runs inference
               against the promoted model, reads and downloads reports.
               Cannot train, cannot promote a version, cannot change the
               compute configuration.

The split is deliberate. Training and promotion decide *which model treats
patients*; that is a governance action, not a clinical one. A clinician
using the app for a patient should be looking at the promoted model, not
silently running an experimental checkpoint or switching the compute mode
mid-session.

HIDING THE UI IS NOT ACCESS CONTROL
-----------------------------------
Template conditionals only stop an honest user from clicking a button. The
endpoints stay reachable over HTTP -- anyone can POST to /train with curl.
Every restricted route is therefore guarded server-side with
``require_role``; the template conditionals exist so the UI does not offer
actions that would be refused, not to enforce anything.

PASSWORD STORAGE
----------------
PBKDF2-HMAC-SHA256, per-user random salt, 240k iterations. Chosen over
bcrypt/argon2 to keep the app installable with pip alone on Windows, which
is a stated project constraint. Hashes are compared with
``hmac.compare_digest`` so verification is not timing-variable.

SCOPE AND LIMITATIONS
---------------------
This is research software with a small, locally-administered user list. It
is NOT a clinical identity system: there is no account lockout, no password
rotation, no audit log of clinical actions, no MFA, and sessions are signed
cookies rather than server-side records that can be revoked. Do not put real
patient data behind it without a proper review.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import HTTPException, Request, status

# Role identifiers. Kept as constants so a typo in a route decorator is an
# AttributeError at import time rather than a silently open endpoint.
ROLE_ADMIN = "admin"
ROLE_CLINICIAN = "clinician"
ALL_ROLES = (ROLE_ADMIN, ROLE_CLINICIAN)

ROLE_LABELS = {
    ROLE_ADMIN: "Administrator",
    ROLE_CLINICIAN: "Clinician",
}

PBKDF2_ITERATIONS = 240_000
SALT_BYTES = 16


@dataclass(frozen=True)
class User:
    username: str
    role: str
    display_name: str

    @property
    def is_admin(self) -> bool:
        return self.role == ROLE_ADMIN

    def as_dict(self) -> dict:
        return {
            "username": self.username,
            "role": self.role,
            "display_name": self.display_name,
            "role_label": ROLE_LABELS.get(self.role, self.role),
            "is_admin": self.is_admin,
        }


def hash_password(password: str, salt: Optional[bytes] = None) -> Dict[str, str]:
    """Derive a PBKDF2 hash. Returns the fields to persist, never the password."""
    if not password:
        raise ValueError("Password must not be empty.")
    salt = salt or secrets.token_bytes(SALT_BYTES)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return {
        "algorithm": "pbkdf2_sha256",
        "iterations": str(PBKDF2_ITERATIONS),
        "salt": salt.hex(),
        "hash": digest.hex(),
    }


def verify_password(password: str, record: Dict[str, str]) -> bool:
    """Constant-time password check against a stored record."""
    try:
        salt = bytes.fromhex(record["salt"])
        expected = bytes.fromhex(record["hash"])
        iterations = int(record.get("iterations", PBKDF2_ITERATIONS))
    except (KeyError, ValueError):
        return False
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(candidate, expected)


class UserStore:
    """Users persisted as JSON. Small, local, and file-backed by design.

    The file holds password hashes, so it is gitignored. It is read on each
    access rather than cached, so adding a user with the CLI takes effect
    without restarting the server.
    """

    def __init__(self, path: Path):
        self.path = Path(path)

    def _read(self) -> dict:
        if not self.path.is_file():
            return {"users": {}}
        try:
            data = json.loads(self.path.read_text())
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"{self.path} is not valid JSON: {exc}") from exc
        if "users" not in data:
            raise RuntimeError(f"{self.path} has no 'users' key.")
        return data

    def _write(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(data, indent=2))
        # Best-effort tightening of permissions; a no-op on filesystems that
        # do not support it, which is why it is not relied upon for secrecy.
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            pass

    def exists(self) -> bool:
        return self.path.is_file() and bool(self._read()["users"])

    def list_users(self) -> List[User]:
        data = self._read()
        return [
            User(username=name, role=rec.get("role", ROLE_CLINICIAN),
                  display_name=rec.get("display_name", name))
            for name, rec in sorted(data["users"].items())
        ]

    def get(self, username: str) -> Optional[User]:
        rec = self._read()["users"].get(username.lower())
        if rec is None:
            return None
        return User(username=username.lower(), role=rec.get("role", ROLE_CLINICIAN),
                     display_name=rec.get("display_name", username))

    def add_user(self, username: str, password: str, role: str,
                  display_name: Optional[str] = None, overwrite: bool = False) -> User:
        username = username.strip().lower()
        if not username:
            raise ValueError("Username must not be empty.")
        if role not in ALL_ROLES:
            raise ValueError(f"Unknown role {role!r}; expected one of {ALL_ROLES}.")

        data = self._read()
        if username in data["users"] and not overwrite:
            raise ValueError(f"User {username!r} already exists. Pass overwrite=True to replace.")

        record = hash_password(password)
        record["role"] = role
        record["display_name"] = display_name or username.title()
        data["users"][username] = record
        self._write(data)
        return User(username=username, role=role, display_name=record["display_name"])

    def delete_user(self, username: str) -> bool:
        data = self._read()
        removed = data["users"].pop(username.strip().lower(), None) is not None
        if removed:
            if not any(r.get("role") == ROLE_ADMIN for r in data["users"].values()):
                raise ValueError(
                    "Refusing to delete the last administrator -- the app would become "
                    "unmanageable. Create another admin first."
                )
            self._write(data)
        return removed

    def authenticate(self, username: str, password: str) -> Optional[User]:
        """Return the user on a correct password, else None.

        A missing user still runs a dummy verification so that response time
        does not reveal whether a username exists.
        """
        data = self._read()
        rec = data["users"].get((username or "").strip().lower())
        if rec is None:
            verify_password(password or "", {"salt": "00" * SALT_BYTES, "hash": "00" * 32})
            return None
        if not verify_password(password or "", rec):
            return None
        return User(username=username.strip().lower(), role=rec.get("role", ROLE_CLINICIAN),
                     display_name=rec.get("display_name", username))


# --- request-level helpers -------------------------------------------------

SESSION_KEY = "user"


def current_user(request: Request) -> Optional[User]:
    """The signed-in user for this request, or None."""
    payload = request.session.get(SESSION_KEY)
    if not isinstance(payload, dict):
        return None
    username, role = payload.get("username"), payload.get("role")
    if not username or role not in ALL_ROLES:
        return None
    # Re-read from the store so a deleted or demoted user loses access on
    # their next request rather than when the cookie eventually expires.
    store: UserStore = request.app.state.user_store
    user = store.get(username)
    if user is None or user.role != role:
        return None
    return user


def require_user(request: Request) -> User:
    """FastAPI dependency: any signed-in user."""
    user = current_user(request)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                             detail="Sign-in required.")
    return user


def require_role(*roles: str):
    """FastAPI dependency factory: a signed-in user holding one of ``roles``.

    This is the enforcement point. A route without it is open to any signed-in
    user regardless of what the UI shows.
    """
    if not roles:
        raise ValueError("require_role needs at least one role.")
    unknown = [r for r in roles if r not in ALL_ROLES]
    if unknown:
        raise ValueError(f"Unknown role(s): {unknown}; expected from {ALL_ROLES}.")

    def dependency(request: Request) -> User:
        user = require_user(request)
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(f"This action requires the {' or '.join(roles)} role; "
                        f"you are signed in as {ROLE_LABELS.get(user.role, user.role)}."),
            )
        return user

    return dependency


def sign_in(request: Request, user: User) -> None:
    request.session[SESSION_KEY] = {"username": user.username, "role": user.role}


def sign_out(request: Request) -> None:
    request.session.pop(SESSION_KEY, None)


def resolve_session_secret() -> str:
    """Secret for signing session cookies.

    Read from ``SESSION_SECRET``. When unset, a random per-process secret is
    generated: sessions then survive only until restart, which is safe but
    inconvenient. It is never given a hardcoded default -- a fixed secret
    committed to a repository lets anyone forge a session cookie.
    """
    secret = os.environ.get("SESSION_SECRET", "").strip()
    if secret:
        return secret
    generated = secrets.token_urlsafe(48)
    print("[auth] SESSION_SECRET not set -- using a random per-process secret. "
          "Sessions will not survive a restart. Set SESSION_SECRET for a stable value.")
    return generated
