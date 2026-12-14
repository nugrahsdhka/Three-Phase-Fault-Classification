"""Riwayat prediksi. Hanya milik pengguna login; prediksi guest tidak disimpan."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.common import created_at, timestamp, uuid_pk


def _owner() -> Mapped[uuid.UUID]:
    return mapped_column(ForeignKey("users.id", ondelete="CASCADE"))


def _model_version() -> Mapped[uuid.UUID]:
    # RESTRICT: versi model yang dirujuk riwayat tidak boleh dihapus.
    return mapped_column(ForeignKey("model_versions.id", ondelete="RESTRICT"), index=True)


class Prediction(Base):
    __tablename__ = "predictions"
    __table_args__ = (Index("ix_predictions_user_id_created_at", "user_id", "created_at"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = _owner()
    model_version_id: Mapped[uuid.UUID] = _model_version()
    ia: Mapped[float]
    ib: Mapped[float]
    ic: Mapped[float]
    va: Mapped[float]
    vb: Mapped[float]
    vc: Mapped[float]
    label: Mapped[str] = mapped_column(String(32))
    code: Mapped[str] = mapped_column(String(4))
    votes: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    neighbors: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    warnings: Mapped[list[str]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = created_at()


class BatchPrediction(Base):
    __tablename__ = "batch_predictions"
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'completed', 'failed')", name="status"),
        Index("ix_batch_predictions_user_id_created_at", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = _owner()
    model_version_id: Mapped[uuid.UUID] = _model_version()
    filename: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(16), default="pending", server_default="pending")
    total_rows: Mapped[int] = mapped_column(default=0, server_default="0")
    succeeded_rows: Mapped[int] = mapped_column(default=0, server_default="0")
    failed_rows: Mapped[int] = mapped_column(default=0, server_default="0")
    created_at: Mapped[datetime] = created_at()
    completed_at: Mapped[datetime | None] = timestamp(nullable=True)

    items: Mapped[list["BatchPredictionItem"]] = relationship(
        back_populates="batch", cascade="all, delete-orphan", passive_deletes=True
    )


class BatchPredictionItem(Base):
    """Satu baris input. Kepemilikan mengikuti batch induknya."""

    __tablename__ = "batch_prediction_items"
    __table_args__ = (UniqueConstraint("batch_id", "row_number"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    batch_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("batch_predictions.id", ondelete="CASCADE")
    )
    row_number: Mapped[int]
    # Nullable: baris yang gagal divalidasi tetap dicatat beserta errornya.
    ia: Mapped[float | None]
    ib: Mapped[float | None]
    ic: Mapped[float | None]
    va: Mapped[float | None]
    vb: Mapped[float | None]
    vc: Mapped[float | None]
    label: Mapped[str | None] = mapped_column(String(32))
    code: Mapped[str | None] = mapped_column(String(4))
    warnings: Mapped[list[str] | None] = mapped_column(JSONB)
    error: Mapped[str | None] = mapped_column(Text)

    batch: Mapped[BatchPrediction] = relationship(back_populates="items")
