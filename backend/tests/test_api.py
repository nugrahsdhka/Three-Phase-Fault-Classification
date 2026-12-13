from fastapi import APIRouter
from fastapi.testclient import TestClient
from pydantic import BaseModel
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.database.session import get_db
from app.main import create_app
from tests.conftest import make_settings


class Probe(BaseModel):
    value: float


def app_with_probe_routes():
    """Route khusus test untuk memicu jalur error; tidak ada di aplikasi."""
    app = create_app(make_settings(cors_origins="http://allowed.test"))
    router = APIRouter()

    @router.post("/probe")
    def probe(body: Probe):
        return body

    @router.get("/boom")
    def boom():
        raise RuntimeError("detail internal rahasia")

    @router.get("/domain")
    def domain():
        raise AppError(409, "conflict", "Sudah ada.")

    app.include_router(router)
    return app


def test_liveness(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "0.1.0"}
    assert response.headers["x-request-id"]


def test_readiness_reports_unreachable_database():
    app = create_app(make_settings())
    dead = create_engine(
        "postgresql+psycopg://u:p@127.0.0.1:1/x", connect_args={"connect_timeout": 2}
    )

    def broken_db():
        with Session(dead) as db:
            yield db

    app.dependency_overrides[get_db] = broken_db
    response = TestClient(app).get("/api/v1/health/ready")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "database": "unavailable"}


def test_readiness_with_real_database(real_database, client):
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_not_found_uses_error_envelope(client):
    error = client.get("/api/v1/nope").json()["error"]
    assert error["code"] == "not_found"
    assert error["request_id"] != "-"


def test_validation_error_does_not_echo_input():
    response = TestClient(app_with_probe_routes()).post("/probe", json={"value": "rahasia123"})
    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"] == "body.value"
    assert "rahasia123" not in response.text


def test_domain_error():
    response = TestClient(app_with_probe_routes()).get("/domain")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


def test_unhandled_error_is_hidden_and_keeps_headers():
    response = TestClient(app_with_probe_routes()).get(
        "/boom", headers={"Origin": "http://allowed.test", "X-Request-ID": "abc-123"}
    )
    assert response.status_code == 500
    assert "rahasia" not in response.text
    assert response.json()["error"]["request_id"] == "abc-123"
    assert response.headers["access-control-allow-origin"] == "http://allowed.test"


def test_unsafe_request_id_is_replaced(client):
    response = client.get("/api/v1/health", headers={"X-Request-ID": "a b;c"})
    assert response.headers["x-request-id"] != "a b;c"


def test_cors_allows_only_listed_origin(client):
    ok = client.get("/api/v1/health", headers={"Origin": "http://allowed.test"})
    bad = client.get("/api/v1/health", headers={"Origin": "http://evil.test"})
    assert ok.headers["access-control-allow-origin"] == "http://allowed.test"
    assert "access-control-allow-origin" not in bad.headers


def test_docs_disabled_in_production():
    client = TestClient(create_app(make_settings(app_env="production")))
    assert client.get("/api/docs").status_code == 404
    assert client.get("/api/openapi.json").status_code == 404
