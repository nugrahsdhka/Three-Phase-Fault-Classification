"""Model ORM. Impor setiap model di sini agar terbaca oleh Alembic."""

from app.database.base import Base
from app.models.model_registry import ModelActivation, ModelVersion, TrainingRecord
from app.models.prediction import BatchPrediction, BatchPredictionItem, Prediction
from app.models.user import Role, User, UserSession

__all__ = [
    "Base",
    "BatchPrediction",
    "BatchPredictionItem",
    "ModelActivation",
    "ModelVersion",
    "Prediction",
    "Role",
    "TrainingRecord",
    "User",
    "UserSession",
]
