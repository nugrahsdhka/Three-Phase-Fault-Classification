import uuid
from datetime import datetime

from pydantic import BaseModel


class ModelVersionOut(BaseModel):
    id: uuid.UUID
    name: str
    algorithm: str
    feature_set: str
    is_active: bool
    created_at: datetime


class TrainingRecordOut(BaseModel):
    id: uuid.UUID
    status: str
    model_version_id: uuid.UUID | None
    created_at: datetime
    finished_at: datetime | None
