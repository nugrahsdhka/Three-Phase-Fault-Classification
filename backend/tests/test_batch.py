"""Prediksi batch, penyimpanan riwayat, dan hak akses."""

import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.ml import legacy
from app.models import (
    Base,
    BatchPrediction,
    BatchPredictionItem,
    Prediction,
    UserSession,
)
from app.services import csv_input
from tests.test_auth import login, register

COLS = legacy.config.FEATURE_COLS
SINGLE = "/api/v1/predictions"
BATCH = "/api/v1/predictions/batch"
VALIDATE = "/api/v1/predictions/batch/validate"
DATASET = Path(legacy.config.DATA_PATH)
HEADER = "Ia,Ib,Ic,Va,Vb,Vc"
ROW = "-151.29,-9.68,85.8,0.40,-0.13,-0.27"
BODY = dict(zip([c.lower() for c in COLS], map(float, ROW.split(",")), strict=True))
MIXED = f"{HEADER}\n{ROW}\nabc,1,1,1,1,1\n{ROW}\n"


def post_csv(client, text, url=BATCH, headers=None, **params):
    content = text if isinstance(text, bytes) else text.encode()
    return client.post(
        url, content=content, params=params, headers={"Content-Type": "text/csv"} | (headers or {})
    )


def table_counts(db) -> dict[str, int]:
    db.rollback()
    return {
        name: db.scalar(select(func.count()).select_from(table))
        for name, table in Base.metadata.tables.items()
    }


def signed_in(client, email="ani@example.com"):
    register(client, email=email)
    return {"X-CSRF-Token": login(client, email=email).json()["csrf_token"]}


def error_code(response):
    return response.json()["error"]["code"]


# --- parser CSV ------------------------------------------------------------------


def test_original_dataset_is_accepted_unchanged():
    parsed = csv_input.parse(DATASET.read_bytes())
    assert parsed.ignored_columns == ["G", "C", "B", "A"]
    assert len(parsed.rows) == 7861 and not any(r.error for r in parsed.rows)


@pytest.mark.parametrize(
    "content",
    [
        f"{HEADER}\n{ROW}\n",
        f"\ufeff{HEADER}\r\n{ROW}\r\n",
        "Ia;Ib;Ic;Va;Vb;Vc\n-151,29;-9,68;85,8;0,40;-0,13;-0,27\n",
        "Ia\tIb\tIc\tVa\tVb\tVc\n" + ROW.replace(",", "\t") + "\n",
        " vc , VB,va,ic,ib,ia,catatan\n-0.27,-0.13,0.40,85.8,-9.68,-151.29,x\n",
        f"{HEADER},,\n{ROW},,\n\n,,,,,,,\n",
    ],
    ids=["koma", "bom-crlf", "titik-koma", "tab", "urutan-bebas", "kolom-kosong"],
)
def test_supported_csv_variants(content):
    (row,) = csv_input.parse(content.encode()).rows
    assert row.error is None
    assert {c.lower(): v for c, v in row.values.items()} == BODY


@pytest.mark.parametrize(
    ("content", "code"),
    [
        (b"", "empty_file"),
        (b"  \n \n", "empty_file"),
        (b"Ia,Ib,Ic,Va,Vb\n1,2,3,4,5\n", "missing_columns"),
        (b"1,2,3,4,5,6\n", "missing_columns"),
        (f"{HEADER},ia\n{ROW},1\n".encode(), "duplicate_columns"),
        (f"{HEADER}\n".encode(), "no_data_rows"),
        (f'{HEADER}\n"1,2,3,4,5,6\n'.encode(), "invalid_csv"),
        (b"PK\x03\x04\x00\x00", "invalid_csv"),
        (HEADER.encode("utf-16"), "invalid_csv"),
        ((HEADER + "\n" + "1,1,1,1,1,1\n" * 10_001).encode(), "too_many_rows"),
        (b"a" * (csv_input.MAX_BYTES + 1), "file_too_large"),
    ],
)
def test_structural_errors_reject_the_file(served, db, content, code):
    client, _ = served
    for url in (VALIDATE, BATCH):
        response = post_csv(client, content, url)
        assert error_code(response) == code
        assert response.status_code == (413 if code == "file_too_large" else 422)
    assert db.scalar(select(func.count()).select_from(BatchPrediction)) == 0


def test_missing_columns_are_named(client):
    response = post_csv(client, "Ia,Ib,Ic,Va\n1,2,3,4\n", VALIDATE)
    assert response.json()["error"]["message"] == "Kolom wajib tidak ada: Vb, Vc."


@pytest.mark.parametrize(
    ("cells", "message"),
    [
        (",1,1,1,1,1", "Ia kosong"),
        ("1,abc,1,1,1,1", "Ib bukan angka"),
        ("1,1,nan,1,1,1", "Ic bukan angka"),
        ("1,1,1,inf,1,1", "Va bukan angka"),
        ('1,1,1,1,"1,5",1', "Vb bukan angka"),
        ("1,1,1,1,1,1_000", "Vc bukan angka"),
        ("1e999,1,1,1,1,1", "Ia di luar batas"),
        ("2000000,1,1,1,1,1", "Ia di luar batas"),
        ("1,1,1,1,1", "Jumlah kolom 5"),
        ("1,1,1,1,1,1,1", "Jumlah kolom 7"),
    ],
)
def test_invalid_values_are_reported_per_row(client, cells, message):
    data = post_csv(client, f"{HEADER}\n{ROW}\n{cells}\n", VALIDATE).json()
    assert (data["total_rows"], data["valid_rows"], data["invalid_rows"]) == (2, 1, 1)
    (error,) = data["errors"]
    assert error["row"] == 3 and error["error"].startswith(message)


def test_preview_keeps_original_text_and_is_limited(client):
    data = post_csv(client, f"{HEADER}\n" + f"{ROW}\n" * 25, VALIDATE).json()
    assert data["total_rows"] == 25 and len(data["preview"]) == 10
    assert data["preview"][0] == {
        "row": 2,
        "values": dict(zip(BODY, ROW.split(","), strict=True)),
        "error": None,
    }


def test_content_type_must_be_csv(client):
    response = client.post(VALIDATE, content=b"x", headers={"Content-Type": "text/plain"})
    assert response.status_code == 415


# --- guest -----------------------------------------------------------------------


def test_guest_requests_create_no_database_record(served, db):
    client, _ = served
    before = table_counts(db)

    single = client.post(SINGLE, json=BODY)
    assert single.status_code == 200
    assert (single.json()["saved"], single.json()["id"]) == (False, None)
    assert single.json()["explanation"]

    assert post_csv(client, MIXED, VALIDATE).status_code == 200
    batch = post_csv(client, MIXED).json()
    assert (batch["saved"], batch["id"]) == (False, None)
    full = post_csv(client, DATASET.read_bytes()).json()
    assert full["summary"]["succeeded_rows"] == 7861 and full["saved"] is False

    assert table_counts(db) == before


def test_batch_result_matches_single_prediction(served):
    client, _ = served
    single = client.post(SINGLE, json=BODY).json()
    data = post_csv(client, MIXED, filename="uji.csv").json()
    assert data["summary"] == {
        "total_rows": 3,
        "succeeded_rows": 2,
        "failed_rows": 1,
        "in_distribution": 2,
        "out_of_distribution": 0,
        "rows_with_warnings": 2 if single["warnings"] else 0,
        "distribution": [{"label": single["prediction"]["label"], "count": 2}],
    }
    first, bad, _ = data["rows"]
    assert first["row"] == 2 and first["input"] == BODY
    for key in ("prediction", "warnings", "explanation"):
        assert first[key] == single[key]
    assert first["nearest_distance"] == pytest.approx(
        single["input_assessment"]["nearest_distance"]
    )
    assert bad == {
        "row": 3,
        "input": None,
        "prediction": None,
        "input_status": None,
        "nearest_distance": None,
        "warnings": [],
        "explanation": [],
        "error": "Ia bukan angka",
    }


def test_batch_without_any_valid_row_is_rejected_and_not_saved(served, db):
    client, _ = served
    headers = signed_in(client)
    response = post_csv(client, f"{HEADER}\nx,1,1,1,1,1\n", headers=headers)
    assert (response.status_code, error_code(response)) == (422, "no_valid_rows")
    assert db.scalar(select(func.count()).select_from(BatchPrediction)) == 0


# --- pengguna login --------------------------------------------------------------


def test_single_prediction_is_saved_for_the_session_user(served, db):
    client, version = served
    headers = signed_in(client)
    data = client.post(SINGLE, json=BODY, headers=headers).json()
    assert data["saved"] is True

    record = db.scalar(select(Prediction))
    owner = db.scalar(select(UserSession.user_id))
    assert (str(record.id), record.user_id) == (data["id"], owner)
    assert record.model_version_id == version.id
    assert {k: getattr(record, k) for k in BODY} == BODY
    assert (record.label, record.code) == (data["prediction"]["label"], data["prediction"]["code"])
    assert record.votes == data["voting"]["distribution"]
    assert record.neighbors == data["neighbors"]
    assert record.warnings == [w["code"] for w in data["warnings"]]

    listed = client.get(SINGLE).json()
    assert listed["total"] == 1 and listed["items"][0]["id"] == data["id"]


def test_batch_prediction_is_saved_with_every_row(served, db):
    client, _ = served
    headers = signed_in(client)
    data = post_csv(client, MIXED, headers=headers, filename="../C:\\data\\uji.csv").json()
    assert data["saved"] is True and data["filename"] == "uji.csv"

    batch = db.scalar(select(BatchPrediction))
    assert str(batch.id) == data["id"] and batch.status == "completed" and batch.completed_at
    assert (batch.total_rows, batch.succeeded_rows, batch.failed_rows) == (3, 2, 1)
    assert batch.user_id == db.scalar(select(UserSession.user_id))
    items = db.scalars(select(BatchPredictionItem).order_by(BatchPredictionItem.row_number)).all()
    assert [(i.row_number, i.error) for i in items] == [(2, None), (3, "Ia bukan angka"), (4, None)]
    assert items[0].ia == BODY["ia"] and items[0].label == data["rows"][0]["prediction"]["label"]
    assert items[1].ia is None and items[1].label is None
    # Batch tidak membuat record prediksi tunggal.
    assert db.scalar(select(func.count()).select_from(Prediction)) == 0

    assert client.get("/api/v1/predictions/batches").json()["total"] == 1
    detail = client.get(f"/api/v1/predictions/batches/{data['id']}").json()
    assert [i["row_number"] for i in detail["items"]] == [2, 3, 4]


def test_whole_original_dataset_is_saved_for_a_user(served, db):
    client, _ = served
    headers = signed_in(client)
    data = post_csv(client, DATASET.read_bytes(), headers=headers).json()
    assert data["saved"] and data["summary"]["succeeded_rows"] == 7861
    assert db.scalar(select(func.count()).select_from(BatchPredictionItem)) == 7861


# --- akses tidak sah -------------------------------------------------------------


@pytest.mark.parametrize("path", ["", "/batches", f"/batches/{uuid.uuid4()}", f"/{uuid.uuid4()}"])
def test_history_requires_login(served, path):
    client, _ = served
    assert client.get(SINGLE + path).status_code == 401


def test_users_only_see_their_own_history(served, app, db):
    client, _ = served
    headers = signed_in(client)
    single_id = client.post(SINGLE, json=BODY, headers=headers).json()["id"]
    batch_id = post_csv(client, MIXED, headers=headers).json()["id"]

    other = TestClient(app, base_url="https://testserver")
    signed_in(other, "budi@example.com")
    assert other.get(SINGLE).json() == {"items": [], "total": 0}
    assert other.get(f"{SINGLE}/batches").json() == {"items": [], "total": 0}
    assert other.get(f"{SINGLE}/{single_id}").status_code == 404
    assert other.get(f"{SINGLE}/batches/{batch_id}").status_code == 404


def test_csrf_is_required_for_logged_in_users(served, db):
    client, _ = served
    signed_in(client)
    assert client.post(SINGLE, json=BODY).status_code == 403
    assert post_csv(client, MIXED).status_code == 403
    assert post_csv(client, MIXED, VALIDATE).status_code == 403
    assert post_csv(client, MIXED, headers={"X-CSRF-Token": "salah"}).status_code == 403
    assert db.scalar(select(func.count()).select_from(BatchPrediction)) == 0


def test_dead_session_is_rejected_instead_of_silently_treated_as_guest(served):
    client, _ = served
    headers = signed_in(client)
    client.cookies.clear()
    assert client.post(SINGLE, json=BODY, headers=headers).status_code == 401
    assert post_csv(client, MIXED, headers=headers).status_code == 401


def test_foreign_origin_is_rejected(served):
    client, _ = served
    response = post_csv(client, MIXED, headers={"Origin": "https://jahat.test"})
    assert (response.status_code, error_code(response)) == (403, "origin_not_allowed")


def test_client_cannot_choose_the_owner(served, db):
    client, _ = served
    headers = signed_in(client)
    victim = str(uuid.uuid4())
    body = BODY | {"user_id": victim}
    assert client.post(SINGLE, json=body, headers=headers).status_code == 422

    csv_text = f"{HEADER},user_id\n{ROW},{victim}\n"
    assert post_csv(client, csv_text, headers=headers, user_id=victim).status_code == 200
    assert db.scalar(select(BatchPrediction.user_id)) == db.scalar(select(UserSession.user_id))
