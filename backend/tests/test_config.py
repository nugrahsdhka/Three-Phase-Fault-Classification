import pytest
from pydantic import ValidationError

from tests.conftest import make_settings


def test_wildcard_cors_rejected():
    with pytest.raises(ValidationError):
        make_settings(cors_origins="*")


def test_empty_password_rejected():
    with pytest.raises(ValidationError):
        make_settings(postgres_password="")


def test_special_characters_in_password_survive():
    url = make_settings(postgres_password="p@ss:/w#rd").database_url
    assert url.password == "p@ss:/w#rd"
    assert "p@ss" not in str(url)


def test_production_requires_secure_cookie():
    with pytest.raises(ValidationError):
        make_settings(app_env="production", session_cookie_secure=False)


def test_cookie_name_follows_secure_flag():
    assert make_settings().session_cookie_name == "__Host-phaseguard_session"
    assert make_settings(session_cookie_secure=False).session_cookie_name == "phaseguard_session"
