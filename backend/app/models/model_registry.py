"""Versi model, riwayat training, dan riwayat aktivasi. Diisi mulai tahap ML."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text, text, true
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.common import created_at, optional_user_fk, timestamp, uuid_pk


class ModelVersion(Base):
    __tablename__ = "model_versions"
    __table_args__ = (
        CheckConstraint("feature_set IN ('raw', 'residual', 'extended')", name="feature_set"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(100), unique=True)
    algorithm: Mapped[str] = mapped_column(String(50))
    feature_set: Mapped[str] = mapped_column(String(16))
    params: Mapped[dict[str, Any]] = mapped_column(JSONB)
    metrics: Mapped[dict[str, Any]] = mapped_column(JSONB)
    library_versions: Mapped[dict[str, Any]] = mapped_column(JSONB)
    artifact_path: Mapped[str] = mapped_column(String(500))
    artifact_sha256: Mapped[str] = mapped_column(String(64))
    dataset_sha256: Mapped[str] = mapped_column(String(64))
    created_by: Mapped[uuid.UUID | None] = optional_user_fk()
    created_at: Mapped[datetime] = created_at()

    activations: Mapped[list["ModelActivation"]] = relationship(back_populates="model_version")


class ModelActivation(Base):
    """Satu baris per aktivasi; hanya boleh ada satu baris yang sedang berlaku."""

    __tablename__ = "model_activations"
    __table_args__ = (
        CheckConstraint("is_current = (deactivated_at IS NULL)", name="current_state"),
        Index(
            "uq_model_activations_current",
            "is_current",
            unique=True,
            postgresql_where=text("is_current"),
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    model_version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("model_versions.id", ondelete="RESTRICT"), index=True
    )
    activated_by: Mapped[uuid.UUID | None] = optional_user_fk()
    activated_at: Mapped[datetime] = created_at()
    deactivated_at: Mapped[datetime | None] = timestamp(nullable=True)
    is_current: Mapped[bool] = mapped_column(default=True, server_default=true())

    model_version: Mapped[ModelVersion] = relationship(back_populates="activations")


class TrainingRecord(Base):
    __tablename__ = "training_records"
    __table_args__ = (
        CheckConstraint("status IN ('queued', 'running', 'succeeded', 'failed')", name="status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    status: Mapped[str] = mapped_column(String(16), default="queued", server_default="queued")
    requested_config: Mapped[dict[str, Any]] = mapped_column(JSONB)
    model_version_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("model_versions.id", ondelete="SET NULL"), index=True
    )
    requested_by: Mapped[uuid.UUID | None] = optional_user_fk()
    log_path: Mapped[str | None] = mapped_column(String(500))
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at()
    started_at: Mapped[datetime | None] = timestamp(nullable=True)
    finished_at: Mapped[datetime | None] = timestamp(nullable=True)
