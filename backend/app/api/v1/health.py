from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app import __version__
from app.database.session import get_db
from app.schemas.health import Liveness, Readiness
from app.services.health import database_is_reachable

router = APIRouter(prefix="/health", tags=["health"])


@router.get("", response_model=Liveness)
def liveness() -> Liveness:
    """Proses API hidup. Tidak menyentuh database."""
    return Liveness(status="ok", version=__version__)


@router.get("/ready", response_model=Readiness, responses={503: {"model": Readiness}})
def readiness(response: Response, db: Session = Depends(get_db)) -> Readiness:
    """API siap melayani: database dapat dihubungi."""
    if database_is_reachable(db):
        return Readiness(status="ok", database="ok")
    response.status_code = 503
    return Readiness(status="unavailable", database="unavailable")
