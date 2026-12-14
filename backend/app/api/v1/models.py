"""Model Management, khusus admin. Training dan aktivasi menyusul."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.authentication.dependencies import require_admin
from app.database.session import get_db
from app.schemas.model_registry import ModelVersionOut, TrainingRecordOut
from app.services import model_registry

# Dependency di level router: endpoint baru di sini otomatis khusus admin.
router = APIRouter(tags=["model-management"], dependencies=[Depends(require_admin)])


@router.get("/models", response_model=list[ModelVersionOut])
def list_models(db: Session = Depends(get_db)):
    return model_registry.list_model_versions(db)


@router.get("/training-records", response_model=list[TrainingRecordOut])
def list_training(db: Session = Depends(get_db)):
    return model_registry.list_training_records(db)
