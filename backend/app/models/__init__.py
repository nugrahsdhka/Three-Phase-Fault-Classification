"""Model ORM. Impor setiap model di sini agar terbaca oleh Alembic.

Belum ada tabel: desain tabel users/sessions difinalkan pada tahap authentication.
"""

from app.database.base import Base

__all__ = ["Base"]
