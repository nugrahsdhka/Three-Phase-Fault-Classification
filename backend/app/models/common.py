"""Kolom yang dipakai bersama."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column


def uuid_pk() -> Mapped[uuid.UUID]:
    return mapped_column(primary_key=True, default=uuid.uuid4)


def created_at() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), server_default=func.now())


def timestamp(**kwargs) -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), **kwargs)


def optional_user_fk() -> Mapped[uuid.UUID | None]:
    """Jejak pelaku; riwayat tetap ada walau akunnya dihapus."""
    return mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
