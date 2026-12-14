from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.authentication import sessions
from app.authentication.dependencies import get_app_settings, require_session
from app.core.config import Settings
from app.database.session import get_db
from app.models import User, UserSession
from app.schemas.auth import LoginRequest, RegisterRequest, SessionOut, UserOut
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["auth"])

_WINDOW = 15 * 60


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _start_session(
    db: Session, user: User, request: Request, response: Response, settings: Settings
) -> SessionOut:
    """Sesi selalu baru saat login; sesi lama pada browser ini dibuang."""
    old = request.cookies.get(settings.session_cookie_name)
    if old:
        sessions.delete_session_by_token(db, old)
    token, session = sessions.create_session(db, user, settings)
    db.commit()
    sessions.set_session_cookie(response, token, settings)
    response.headers["Cache-Control"] = "no-store"
    return SessionOut(user=UserOut.model_validate(user), csrf_token=session.csrf_token)


@router.post("/register", response_model=SessionOut, status_code=201)
def register(
    body: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> SessionOut:
    request.app.state.rate_limiter.hit(f"register:{_client_ip(request)}", 10, 60 * 60)
    # Role tidak pernah berasal dari klien: registrasi publik selalu "user".
    user = auth_service.create_user(db, body.email, body.password)
    return _start_session(db, user, request, response, settings)


@router.post("/login", response_model=SessionOut)
def login(
    body: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> SessionOut:
    limiter = request.app.state.rate_limiter
    ip = _client_ip(request)
    account_key = f"login:{ip}:{body.email}"
    limiter.hit(f"login-ip:{ip}", 30, _WINDOW)
    limiter.hit(account_key, 5, _WINDOW)
    user = auth_service.authenticate(db, body.email, body.password)
    limiter.reset(account_key)
    return _start_session(db, user, request, response, settings)


@router.post("/logout", status_code=204)
def logout(
    response: Response,
    session: UserSession = Depends(require_session),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> None:
    db.delete(session)
    db.commit()
    sessions.clear_session_cookie(response, settings)


@router.get("/me", response_model=SessionOut)
def me(response: Response, session: UserSession = Depends(require_session)) -> SessionOut:
    response.headers["Cache-Control"] = "no-store"
    return SessionOut(user=UserOut.model_validate(session.user), csrf_token=session.csrf_token)
