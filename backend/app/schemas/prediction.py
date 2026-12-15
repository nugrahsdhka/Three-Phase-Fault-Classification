import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class PredictionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    model_version_id: uuid.UUID
    ia: float
    ib: float
    ic: float
    va: float
    vb: float
    vc: float
    label: str
    code: str
    votes: list[dict[str, Any]]
    neighbors: list[dict[str, Any]]
    warnings: list[str]
    created_at: datetime


class PredictionPage(BaseModel):
    items: list[PredictionOut]
    total: int


class BatchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    model_version_id: uuid.UUID
    filename: str
    status: str
    total_rows: int
    succeeded_rows: int
    failed_rows: int
    created_at: datetime


class BatchPage(BaseModel):
    items: list[BatchOut]
    total: int


class BatchItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    row_number: int
    ia: float | None
    ib: float | None
    ic: float | None
    va: float | None
    vb: float | None
    vc: float | None
    label: str | None
    code: str | None
    warnings: list[str] | None
    error: str | None


class BatchDetail(BatchOut):
    items: list[BatchItemOut]
