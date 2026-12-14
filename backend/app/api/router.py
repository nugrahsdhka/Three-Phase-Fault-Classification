from fastapi import APIRouter

from app.api.v1 import auth, health, models, predictions

api_v1 = APIRouter(prefix="/api/v1")
for module in (health, auth, predictions, models):
    api_v1.include_router(module.router)
