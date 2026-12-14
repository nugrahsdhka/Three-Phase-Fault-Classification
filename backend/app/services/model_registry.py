from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ModelActivation, ModelVersion, TrainingRecord
from app.schemas.model_registry import ModelVersionOut, TrainingRecordOut


def list_model_versions(db: Session) -> list[ModelVersionOut]:
    current = db.scalar(select(ModelActivation.model_version_id).where(ModelActivation.is_current))
    versions = db.scalars(select(ModelVersion).order_by(ModelVersion.created_at.desc()))
    return [
        ModelVersionOut(
            id=v.id,
            name=v.name,
            algorithm=v.algorithm,
            feature_set=v.feature_set,
            is_active=v.id == current,
            created_at=v.created_at,
        )
        for v in versions
    ]


def list_training_records(db: Session) -> list[TrainingRecordOut]:
    records = db.scalars(
        select(TrainingRecord).order_by(TrainingRecord.created_at.desc()).limit(100)
    )
    return [TrainingRecordOut.model_validate(r, from_attributes=True) for r in records]
