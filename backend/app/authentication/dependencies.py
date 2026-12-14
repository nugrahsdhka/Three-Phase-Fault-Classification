"""Dependency otorisasi. Identitas pengguna hanya berasal dari cookie sesi.

- get_optional_session : guest diperbolehkan (dipakai fitur prediksi)
- require_session      : wajib login
- require_admin        : wajib role admin
"""

import secrets

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.authentication.sessions import find_session
from app.core.config import Settings
from app.core.errors import AppError
from app.database.session import get_db
from app.models import Role, UserSession

_SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_optional_session(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> UserSession | None:
    token = request.cookies.get(settings.session_cookie_name)
    session = find_session(db, token, settings) if token else None

    # CSRF: setiap request yang mengubah data dengan sesi wajib membawa token sesi itu.
    if session is not None and request.method not in _SAFE_METHODS:
        sent = request.headers.get("x-csrf-token", "")
        if not secrets.compare_digest(sent.encode(), session.csrf_token.encode()):
            raise AppError(403, "csrf_failed", "Token CSRF tidak valid. Muat ulang halaman.")
    return session


def require_session(session: UserSession | None = Depends(get_optional_session)) -> UserSession:
    if session is None:
        raise AppError(401, "not_authenticated", "Silakan masuk terlebih dahulu.")
    return session


def require_admin(session: UserSession = Depends(require_session)) -> UserSession:
    if session.user.role != Role.ADMIN:
        raise AppError(403, "forbidden", "Anda tidak memiliki akses.")
    return session
