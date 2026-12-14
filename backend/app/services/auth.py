from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authentication.passwords import hash_password, needs_rehash, verify_password
from app.core.errors import AppError
from app.models import Role, User, UserSession


def find_user(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email.lower()))


def create_user(db: Session, email: str, password: str, role: Role = Role.USER) -> User:
    user = User(email=email.lower(), password_hash=hash_password(password), role=role)
    db.add(user)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise AppError(409, "email_taken", "Email sudah terdaftar.") from exc
    return user


def authenticate(db: Session, email: str, password: str) -> User:
    user = find_user(db, email)
    valid = verify_password(user.password_hash if user else None, password)
    if not valid or not user.is_active:
        # Pesan sama untuk semua sebab kegagalan.
        raise AppError(401, "invalid_credentials", "Email atau password salah.")
    if needs_rehash(user.password_hash):
        user.password_hash = hash_password(password)
    return user


def set_role(db: Session, user: User, role: Role) -> None:
    """Ubah role dan cabut semua sesi agar hak akses lama tidak tersisa."""
    user.role = role
    db.execute(delete(UserSession).where(UserSession.user_id == user.id))
