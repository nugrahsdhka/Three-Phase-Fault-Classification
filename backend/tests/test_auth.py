"""Test authentication dan authorization terhadap PostgreSQL sungguhan."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi import APIRouter, Depends
from fastapi.testclient import TestClient
from sqlalchemy import select, update

from app import cli
from app.authentication.dependencies import get_optional_session
from app.models import (
    ModelActivation,
    ModelVersion,
    Prediction,
    Role,
    User,
    UserSession,
)
from tests.conftest import make_app

EMAIL = "ani@example.com"
PASSWORD = "kata-sandi-panjang"
COOKIE = "__Host-phaseguard_session"


def register(client, email=EMAIL, password=PASSWORD, **extra):
    return client.post(
        "/api/v1/auth/register", json={"email": email, "password": password, **extra}
    )


def login(client, email=EMAIL, password=PASSWORD, **kwargs):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password}, **kwargs)


def logout(client, csrf):
    return client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf})


# --- registrasi ---------------------------------------------------------------


def test_register_creates_user_with_hashed_password(client, db):
    response = register(client, email="Ani@Example.com")
    assert response.status_code == 201
    assert response.json()["user"]["email"] == EMAIL
    assert response.json()["user"]["role"] == "user"
    assert PASSWORD not in response.text and "password" not in response.text
    user = db.scalar(select(User))
    assert user.password_hash.startswith("$argon2id$")
    assert PASSWORD not in user.password_hash


def test_session_cookie_flags_and_token_is_stored_hashed(client, db):
    response = register(client)
    header = response.headers["set-cookie"]
    for flag in (f"{COOKIE}=", "HttpOnly", "Secure", "SameSite=lax", "Path=/", "Max-Age=43200"):
        assert flag in header
    assert "Domain" not in header
    assert response.headers["cache-control"] == "no-store"
    token = client.cookies[COOKIE]
    stored = db.scalar(select(UserSession))
    assert stored.token_hash != token and len(stored.token_hash) == 64


def test_register_rejects_duplicate_email_case_insensitive(client):
    register(client)
    response = register(client, email="ANI@example.com")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "email_taken"


@pytest.mark.parametrize("extra", [{"role": "admin"}, {"user_id": str(uuid.uuid4())}])
def test_register_rejects_client_supplied_privileges(client, db, extra):
    assert register(client, **extra).status_code == 422
    assert db.scalar(select(User)) is None


@pytest.mark.parametrize(
    "email,password", [("bukan-email", PASSWORD), (EMAIL, "pendek"), (EMAIL, "x" * 129)]
)
def test_register_validates_input_without_echoing_it(client, email, password):
    response = register(client, email=email, password=password)
    assert response.status_code == 422
    assert password not in response.text


def test_register_is_rate_limited(client):
    for n in range(10):
        assert register(client, email=f"u{n}@example.com").status_code == 201
    assert register(client, email="u10@example.com").status_code == 429


# --- login / logout -------------------------------------------------------------


def test_login_and_current_user(client, app):
    register(client)
    other = TestClient(app, base_url="https://testserver")
    body = login(other, email="ANI@EXAMPLE.COM").json()
    me = other.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json() == body


@pytest.mark.parametrize(
    "email,password", [(EMAIL, "salah-sekali-123"), ("tidak@example.com", PASSWORD)]
)
def test_invalid_credentials_look_identical(client, email, password):
    register(client)
    client.cookies.clear()
    response = login(client, email=email, password=password)
    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Email atau password salah."
    assert "set-cookie" not in response.headers


def test_inactive_user_cannot_login_and_loses_session(client, db):
    register(client)
    db.execute(update(User).values(is_active=False))
    db.commit()
    assert client.get("/api/v1/auth/me").status_code == 401
    assert login(client).status_code == 401


def test_repeated_failures_are_rate_limited(client):
    register(client)
    for _ in range(5):
        assert login(client, password="salah-sekali-123").status_code == 401
    blocked = login(client)
    assert blocked.status_code == 429
    assert int(blocked.headers["retry-after"]) > 0


def test_login_rotates_session(client, db):
    register(client)
    first = client.cookies[COOKIE]
    login(client)
    assert client.cookies[COOKIE] != first
    assert len(db.scalars(select(UserSession)).all()) == 1


def test_logout_invalidates_session_server_side(client, db):
    csrf = register(client).json()["csrf_token"]
    stolen = client.cookies[COOKIE]
    response = logout(client, csrf)
    assert response.status_code == 204
    assert "Max-Age=0" in response.headers["set-cookie"]
    assert db.scalar(select(UserSession)) is None
    client.cookies.set(COOKIE, stolen)
    assert client.get("/api/v1/auth/me").status_code == 401


def test_forged_cookie_is_rejected(client):
    register(client)
    client.cookies.clear()
    client.cookies.set(COOKIE, "token-karangan")
    assert client.get("/api/v1/auth/me").status_code == 401


# --- CSRF dan origin --------------------------------------------------------------


def test_logout_requires_csrf_token_of_own_session(client, app):
    register(client)
    other = TestClient(app, base_url="https://testserver")
    foreign = register(other, email="budi@example.com").json()["csrf_token"]
    for headers in ({}, {"X-CSRF-Token": "salah"}, {"X-CSRF-Token": foreign}):
        response = client.post("/api/v1/auth/logout", headers=headers)
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "csrf_failed"
    assert client.get("/api/v1/auth/me").status_code == 200


def test_cross_origin_post_is_rejected(client):
    register(client)
    client.cookies.clear()
    evil = login(client, headers={"Origin": "https://evil.test"})
    assert evil.status_code == 403
    assert evil.json()["error"]["code"] == "origin_not_allowed"
    assert login(client, headers={"Origin": "null"}).status_code == 403
    assert login(client, headers={"Origin": "https://testserver"}).status_code == 200
    assert login(client, headers={"Origin": "http://allowed.test"}).status_code == 200


# --- kedaluwarsa -------------------------------------------------------------------


@pytest.mark.parametrize(
    "values",
    [
        {"expires_at": timedelta(seconds=-1)},
        {"last_seen_at": timedelta(minutes=-61)},
    ],
    ids=["absolute", "idle"],
)
def test_expired_session_is_rejected_and_deleted(client, db, values):
    register(client)
    now = datetime.now(UTC)
    db.execute(update(UserSession).values({k: now + v for k, v in values.items()}))
    db.commit()
    assert client.get("/api/v1/auth/me").status_code == 401
    assert db.scalar(select(UserSession)) is None


def test_activity_extends_idle_window_but_not_absolute_limit(client, db):
    register(client)
    past = datetime.now(UTC) - timedelta(minutes=30)
    db.execute(update(UserSession).values(last_seen_at=past))
    db.commit()
    expires = db.scalar(select(UserSession.expires_at))
    assert client.get("/api/v1/auth/me").status_code == 200
    db.expire_all()
    session = db.scalar(select(UserSession))
    assert session.last_seen_at > past + timedelta(minutes=29)
    assert session.expires_at == expires


# --- guest, endpoint terlindungi, role -----------------------------------------------

PROTECTED = ["/api/v1/auth/me", "/api/v1/predictions", f"/api/v1/predictions/{uuid.uuid4()}"]
ADMIN_ONLY = ["/api/v1/models", "/api/v1/training-records"]


@pytest.mark.parametrize("path", PROTECTED + ADMIN_ONLY)
def test_guest_is_rejected_from_protected_endpoints(client, path):
    response = client.get(path)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "not_authenticated"


def test_guest_dependency_allows_anonymous_and_identifies_user(db):
    """Kebijakan untuk endpoint prediksi nanti; diuji lewat route khusus test."""
    app = make_app()
    router = APIRouter()

    @router.post("/probe")
    def probe(session=Depends(get_optional_session)):
        return {"user": session.user.email if session else None}

    app.include_router(router)
    client = TestClient(app, base_url="https://testserver")
    assert client.post("/probe").json() == {"user": None}
    csrf = register(client).json()["csrf_token"]
    assert client.post("/probe").status_code == 403  # login tanpa token CSRF
    assert client.post("/probe", headers={"X-CSRF-Token": csrf}).json() == {"user": EMAIL}


@pytest.mark.parametrize("path", ADMIN_ONLY)
def test_regular_user_cannot_manage_models(client, path):
    register(client)
    response = client.get(path)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"


def test_admin_from_cli_can_manage_models(client, db):
    cli.create_admin(db, "admin@example.com", PASSWORD)
    login(client, email="admin@example.com")
    for path in ADMIN_ONLY:
        response = client.get(path)
        assert response.status_code == 200
        assert response.json() == []


def test_role_change_revokes_sessions(client, db):
    register(client)
    cli.change_role(db, EMAIL, Role.ADMIN)
    assert client.get("/api/v1/auth/me").status_code == 401
    assert login(client).json()["user"]["role"] == "admin"
    assert client.get("/api/v1/models").status_code == 200


# --- kepemilikan riwayat ---------------------------------------------------------------


def seed_model(db) -> ModelVersion:
    model = ModelVersion(
        name="fixture-test",
        algorithm="knn",
        feature_set="raw",
        params={},
        metrics={},
        library_versions={},
        artifact_path="-",
        artifact_sha256="0" * 64,
        dataset_sha256="0" * 64,
    )
    db.add(model)
    db.flush()
    return model


def seed_prediction(db, email, model) -> Prediction:
    """Data fixture khusus database test; aplikasi tidak pernah membuat baris palsu."""
    user = db.scalar(select(User).where(User.email == email))
    zero = {name: 0.0 for name in ("ia", "ib", "ic", "va", "vb", "vc")}
    row = Prediction(
        user_id=user.id,
        model_version_id=model.id,
        label="fixture",
        code="0000",
        votes=[],
        neighbors=[],
        warnings=[],
        **zero,
    )
    db.add(row)
    db.commit()
    return row


def test_history_only_contains_own_predictions(client, app, db):
    other = TestClient(app, base_url="https://testserver")
    register(client)
    register(other, email="budi@example.com")
    model = seed_model(db)
    mine = seed_prediction(db, EMAIL, model)
    theirs = seed_prediction(db, "budi@example.com", model)

    page = client.get("/api/v1/predictions").json()
    assert page["total"] == 1 and page["items"][0]["id"] == str(mine.id)
    assert client.get(f"/api/v1/predictions/{mine.id}").status_code == 200
    assert client.get(f"/api/v1/predictions/{theirs.id}").status_code == 404
    # Parameter user_id dari klien tidak berpengaruh.
    spoofed = client.get(f"/api/v1/predictions?user_id={theirs.user_id}").json()
    assert [i["id"] for i in spoofed["items"]] == [str(mine.id)]


def test_only_one_model_activation_can_be_current(db):
    from sqlalchemy.exc import IntegrityError

    model = seed_model(db)
    db.add(ModelActivation(model_version_id=model.id))
    db.commit()
    db.add(ModelActivation(model_version_id=model.id))
    with pytest.raises(IntegrityError):
        db.commit()
