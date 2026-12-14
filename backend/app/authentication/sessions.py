"""Sesi server-side: token acak di cookie, hanya hash-nya di database."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from fastapi import Response
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import User, UserSession

_TOUCH_INTERVAL = timedelta(minutes=1)


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(db: Session, user: User, settings: Settings) -> tuple[str, UserSession]:
    """Buat sesi baru. Token asli hanya dikembalikan sekali, untuk cookie."""
    now = datetime.now(UTC)
    token = secrets.token_urlsafe(32)
    db.execute(
        delete(UserSession).where(UserSession.user_id == user.id, UserSession.expires_at <= now)
    )
    session = UserSession(
        user=user,
        token_hash=_hash(token),
        csrf_token=secrets.token_urlsafe(32),
        last_seen_at=now,
        expires_at=now + timedelta(hours=settings.session_absolute_hours),
    )
    db.add(session)
    return token, session


def find_session(db: Session, token: str, settings: Settings) -> UserSession | None:
    """Kembalikan sesi yang masih sah; sesi kedaluwarsa atau user nonaktif dihapus."""
    session = db.scalar(select(UserSession).where(UserSession.token_hash == _hash(token)))
    if session is None:
        return None

    now = datetime.now(UTC)
    idle_limit = timedelta(minutes=settings.session_idle_minutes)
    if (
        now >= session.expires_at
        or now - session.last_seen_at >= idle_limit
        or not session.user.is_active
    ):
        db.delete(session)
        db.commit()
        return None

    if now - session.last_seen_at >= _TOUCH_INTERVAL:
        session.last_seen_at = now
        db.commit()
    return session


def delete_session_by_token(db: Session, token: str) -> None:
    db.execute(delete(UserSession).where(UserSession.token_hash == _hash(token)))


def set_session_cookie(response: Response, token: str, settings: Settings) -> None:
    response.set_cookie(
        settings.session_cookie_name,
        token,
        max_age=settings.session_absolute_hours * 3600,
        path="/",
        secure=settings.session_cookie_secure,
        httponly=True,
        samesite="lax",
    )


def clear_session_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        settings.session_cookie_name,
        path="/",
        secure=settings.session_cookie_secure,
        httponly=True,
        samesite="lax",
    )
