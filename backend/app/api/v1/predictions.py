"""Prediksi tunggal dan batch (guest boleh), serta riwayat milik pengguna login."""

import uuid

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.authentication.dependencies import get_optional_session, require_session
from app.core.errors import AppError
from app.database.session import get_db
from app.models import UserSession
from app.schemas.inference import (
    BatchResponse,
    BatchValidation,
    PredictionRequest,
    PredictionResponse,
)
from app.schemas.prediction import (
    BatchDetail,
    BatchItemOut,
    BatchOut,
    BatchPage,
    PredictionOut,
    PredictionPage,
)
from app.services import csv_input, history, prediction

router = APIRouter(prefix="/predictions", tags=["predictions"])

_LIMIT = Query(20, ge=1, le=100)
_OFFSET = Query(0, ge=0, le=1_000_000)


def prediction_session(
    request: Request,
    # Untuk pengguna login, dependency ini tetap mewajibkan token CSRF.
    session: UserSession | None = Depends(get_optional_session),
) -> UserSession | None:
    """Guest boleh. Klien yang mengaku login tetapi sesinya sudah mati ditolak.

    Tanpa ini, hasil pengguna yang sesinya berakhir diam-diam tidak tersimpan.
    """
    if session is None and "x-csrf-token" in request.headers:
        raise AppError(401, "not_authenticated", "Sesi sudah berakhir. Masuk lagi atau ulangi.")
    return session


def _owner(session: UserSession | None) -> uuid.UUID | None:
    return session.user_id if session else None


async def csv_body(request: Request) -> bytes:
    """Isi file CSV sebagai body mentah, dihentikan begitu melewati batas."""
    if request.headers.get("content-type", "").split(";")[0].strip().lower() != "text/csv":
        raise AppError(415, "unsupported_media_type", "Kirim file sebagai text/csv.")
    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > csv_input.MAX_BYTES:
            raise csv_input.too_large()
    return bytes(body)


@router.post("", response_model=PredictionResponse)
def predict(
    body: PredictionRequest,
    request: Request,
    session: UserSession | None = Depends(prediction_session),
    db: Session = Depends(get_db),
) -> PredictionResponse:
    """Klasifikasikan satu sampel. Disimpan ke riwayat hanya bila ada sesi."""
    return prediction.predict(db, request.app.state.model_provider, body, _owner(session))


@router.post("/batch/validate", response_model=BatchValidation)
def validate_batch(
    _session: UserSession | None = Depends(prediction_session),
    content: bytes = Depends(csv_body),
) -> BatchValidation:
    """Periksa struktur dan baris CSV. Tidak pernah menyimpan apa pun."""
    return prediction.validate_batch(csv_input.parse(content))


@router.post("/batch", response_model=BatchResponse)
def predict_batch(
    request: Request,
    filename: str = Query("upload.csv", max_length=1000),
    session: UserSession | None = Depends(prediction_session),
    content: bytes = Depends(csv_body),
    db: Session = Depends(get_db),
) -> BatchResponse:
    """Klasifikasikan seluruh baris valid. Disimpan ke riwayat hanya bila ada sesi."""
    return prediction.predict_batch(
        db,
        request.app.state.model_provider,
        csv_input.parse(content),
        prediction.clean_filename(filename),
        _owner(session),
    )


# Rute /batches harus dideklarasikan sebelum /{prediction_id}.
@router.get("/batches", response_model=BatchPage)
def list_my_batches(
    limit: int = _LIMIT,
    offset: int = _OFFSET,
    session: UserSession = Depends(require_session),
    db: Session = Depends(get_db),
) -> BatchPage:
    items, total = history.list_batches(db, session.user, limit, offset)
    return BatchPage(items=[BatchOut.model_validate(i) for i in items], total=total)


@router.get("/batches/{batch_id}", response_model=BatchDetail)
def get_my_batch(
    batch_id: uuid.UUID,
    session: UserSession = Depends(require_session),
    db: Session = Depends(get_db),
) -> BatchDetail:
    batch, items = history.get_batch(db, session.user, batch_id)
    return BatchDetail(
        **BatchOut.model_validate(batch).model_dump(),
        items=[BatchItemOut.model_validate(i) for i in items],
    )


@router.get("", response_model=PredictionPage)
def list_mine(
    limit: int = _LIMIT,
    offset: int = _OFFSET,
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
