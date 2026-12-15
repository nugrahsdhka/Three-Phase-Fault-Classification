"""Prediksi tunggal (guest boleh) dan riwayat milik pengguna login."""

import uuid

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.authentication.dependencies import get_optional_session, require_session
from app.database.session import get_db
from app.models import UserSession
from app.schemas.inference import PredictionRequest, PredictionResponse
from app.schemas.prediction import PredictionOut, PredictionPage
from app.services import history, prediction

router = APIRouter(prefix="/predictions", tags=["predictions"])


@router.post("", response_model=PredictionResponse)
def predict(
    body: PredictionRequest,
    request: Request,
    # Guest boleh. Untuk pengguna login, dependency ini tetap mewajibkan token CSRF.
    _session: UserSession | None = Depends(get_optional_session),
    db: Session = Depends(get_db),
) -> PredictionResponse:
    """Klasifikasikan satu sampel. Hasil belum disimpan ke riwayat."""
    return prediction.predict(db, request.app.state.model_provider, body)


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
