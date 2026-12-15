import os

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database import session
from app.main import create_app
from app.ml import bootstrap
from app.models import ModelActivation, ModelVersion


def make_settings(**overrides) -> Settings:
    values = dict(
        app_env="test",
        postgres_db="unused",
        postgres_user="unused",
        postgres_password="unused",
    )
    return Settings(_env_file=None, **(values | overrides))


def make_app(**overrides):
    return create_app(make_settings(cors_origins="http://allowed.test", **overrides))


@pytest.fixture
def app():
    return make_app()


@pytest.fixture
def client(app, request):
    # Test authentication dan inference butuh database; test dasar tidak.
    if request.module.__name__.endswith(("test_auth", "test_inference", "test_batch")):
        request.getfixturevalue("db")
    # https agar cookie Secure dikirim kembali oleh klien test.
    return TestClient(app, base_url="https://testserver")


@pytest.fixture
def migrated_engine(real_database):
    settings = get_settings()
    if not settings.postgres_db.endswith("_test"):
        pytest.fail("Test database menghapus data: POSTGRES_DB harus berakhiran _test")
    command.upgrade(Config("alembic.ini"), "head")
    engine = create_engine(settings.database_url)
    yield engine
    engine.dispose()


@pytest.fixture
def db(migrated_engine):
    """Session ke database test yang sudah kosong."""
    with migrated_engine.begin() as connection:
        connection.execute(text("TRUNCATE users, model_versions CASCADE"))
    with Session(migrated_engine, expire_on_commit=False) as session:
        yield session


@pytest.fixture
def real_database():
    """Database sungguhan; dilewati bila environment tidak menyediakannya."""
    if not os.getenv("RUN_DB_TESTS"):
        pytest.skip("set RUN_DB_TESTS=1 dan POSTGRES_* untuk test database")
    for cached in (get_settings, session.get_engine, session._session_factory):
        cached.cache_clear()
    yield
    session.get_engine().dispose()
    for cached in (session.get_engine, session._session_factory):
        cached.cache_clear()


def clone(version: ModelVersion) -> ModelVersion:
    skip = {"id", "created_at"}
    columns = ModelVersion.__table__.columns.keys()
    return ModelVersion(**{c: getattr(version, c) for c in columns if c not in skip})


@pytest.fixture(scope="session")
def trained(tmp_path_factory):
    """Jalankan pipeline asli sekali, lalu siapkan baris registry-nya."""
    root = tmp_path_factory.mktemp("artifacts")
    run_dir = bootstrap._train(root)
    return root, run_dir, bootstrap._build_version(root, run_dir)


@pytest.fixture
def served(app, client, db, trained):
    """API dengan model hasil training terdaftar dan aktif di database test."""
    root, _, template = trained
    version = clone(template)
    db.add(version)
    db.flush()
    db.add(ModelActivation(model_version_id=version.id))
    db.commit()
    app.state.model_provider.root = root
    return client, version
