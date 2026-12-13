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
