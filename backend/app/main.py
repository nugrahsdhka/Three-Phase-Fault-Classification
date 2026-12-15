"""Application factory. Jalankan: uvicorn app.main:create_app --factory"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api.router import api_v1
from app.authentication.origin import OriginCheckMiddleware
from app.authentication.rate_limit import RateLimiter
from app.core.config import Settings, get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import setup_logging
from app.core.middleware import RequestContextMiddleware
from app.ml.artifacts import artifacts_root
from app.ml.inference import ModelProvider


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    setup_logging(settings.log_level)

    docs = settings.app_env != "production"
    app = FastAPI(
        title="PhaseGuard API",
        version=__version__,
        docs_url="/api/docs" if docs else None,
        redoc_url=None,
        openapi_url="/api/openapi.json" if docs else None,
    )
    app.state.settings = settings
    app.state.rate_limiter = RateLimiter()
    app.state.model_provider = ModelProvider(artifacts_root(settings))
    register_exception_handlers(app)
    app.include_router(api_v1)

    app.add_middleware(OriginCheckMiddleware, allowed_origins=settings.cors_origin_list)
    app.add_middleware(RequestContextMiddleware)
    # Ditambahkan terakhir = lapisan terluar, sehingga respons error pun membawa header CORS.
    if settings.cors_origin_list:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origin_list,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
            allow_headers=["Content-Type", "X-CSRF-Token", "X-Request-ID"],
            expose_headers=["X-Request-ID"],
        )
    return app
