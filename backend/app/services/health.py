import logging

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

logger = logging.getLogger("phaseguard.health")


def database_is_reachable(db: Session) -> bool:
    try:
        db.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError as exc:
        # Hanya nama kelas error: pesan driver dapat memuat detail koneksi.
        logger.warning("Database tidak dapat dihubungi (%s)", type(exc).__name__)
        return False
