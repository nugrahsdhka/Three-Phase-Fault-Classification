"""Baca riwayat prediksi. Pembuatan prediksi menyusul pada tahap ML."""

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.authentication.dependencies import require_session
from app.database.session import get_db
from app.models import UserSession
from app.schemas.prediction import PredictionOut, PredictionPage
from app.services import history

router = APIRouter(prefix="/predictions", tags=["predictions"])


@router.get("", response_model=PredictionPage)
def list_mine(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0, le=1_000_000),
    session: UserSession = Depends(require_session),
    db: Session = Depends(get_db),
) -> PredictionPage:
    items, total = history.list_predictions(db, session.user, limit, offset)
    return PredictionPage(items=[PredictionOut.model_validate(i) for i in items], total=total)


@router.get("/{prediction_id}", response_model=PredictionOut)
def get_mine(
    prediction_id: uuid.UUID,
    session: UserSession = Depends(require_session),
    db: Session = Depends(get_db),
):
    return history.get_prediction(db, session.user, prediction_id)
