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
