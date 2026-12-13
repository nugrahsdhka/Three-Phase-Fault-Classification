import os

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.database import session
from app.main import create_app


def make_settings(**overrides) -> Settings:
    values = dict(
        app_env="test",
        postgres_db="unused",
        postgres_user="unused",
        postgres_password="unused",
    )
    return Settings(_env_file=None, **(values | overrides))


@pytest.fixture
def client():
    return TestClient(create_app(make_settings(cors_origins="http://allowed.test")))


@pytest.fixture
def real_database():
    """Database sungguhan; dilewati bila environment tidak menyediakannya."""
    if not os.getenv("RUN_DB_TESTS"):
        pytest.skip("set RUN_DB_TESTS=1 dan POSTGRES_* untuk test database")
    for cached in (session.get_engine, session._session_factory):
        cached.cache_clear()
    yield
    session.get_engine().dispose()
    for cached in (session.get_engine, session._session_factory):
        cached.cache_clear()
