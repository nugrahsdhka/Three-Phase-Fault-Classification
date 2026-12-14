"""Riwayat prediksi. Setiap query dibatasi pada pemilik yang berasal dari sesi."""

import uuid
from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import Prediction, User


def list_predictions(
    db: Session, owner: User, limit: int, offset: int
) -> tuple[Sequence[Prediction], int]:
    mine = Prediction.user_id == owner.id
    total = db.scalar(select(func.count()).select_from(Prediction).where(mine))
    items = db.scalars(
        select(Prediction)
        .where(mine)
        .order_by(Prediction.created_at.desc(), Prediction.id)
        .limit(limit)
        .offset(offset)
    ).all()
    return items, total or 0


def get_prediction(db: Session, owner: User, prediction_id: uuid.UUID) -> Prediction:
    prediction = db.scalar(
        select(Prediction).where(Prediction.id == prediction_id, Prediction.user_id == owner.id)
    )
    if prediction is None:
        # 404 juga untuk milik orang lain, agar keberadaannya tidak bocor.
        raise AppError(404, "not_found", "Riwayat tidak ditemukan.")
    return prediction
