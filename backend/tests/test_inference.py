"""Test integrasi ML. Model dilatih sekali per sesi oleh kode asli (model/main.py).

Kebenaran acuan selalu berasal dari kode asli, bukan angka yang ditulis di test.
"""

import importlib.util
import json
import re

import joblib
import numpy as np
import pandas as pd
import pytest
from sqlalchemy import func, select

from app.ml import artifacts, bootstrap, legacy
from app.ml.faults import describe
from app.ml.inference import LoadedModel, ModelUnavailable, load_model
from app.ml.reliability import assess_input, calibrate, warnings_for
from app.models import ModelActivation, ModelVersion, Prediction
from tests.test_auth import login, register

config = legacy.config
COLS = config.FEATURE_COLS
URL = "/api/v1/predictions"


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


@pytest.fixture(scope="session")
def model(trained) -> LoadedModel:
    root, _, version = trained
    return load_model(version, root)


@pytest.fixture(scope="session")
def original(trained):
    """Data dan pipeline persis seperti yang dipakai implementasi asli."""
    _, run_dir, _ = trained
    data = legacy.data_loader
    df = data.load_data()
    X_train, X_test, y_train, y_test = data.get_split(df)
    train_df, test_df = data.train_test_split(
        df,
        test_size=config.TEST_SIZE,
        random_state=config.RANDOM_STATE,
        stratify=data.build_target(df),
    )
    return {
        "pipeline": joblib.load(run_dir / artifacts.MODEL_FILE),
        "X_train": X_train,
        "X_test": X_test,
        "y_train": y_train,
        "test_rows": legacy.augment.augment(test_df),
        "n_original_train": len(train_df),
    }


def values_of(row) -> dict[str, float]:
    return {c: float(row[c]) for c in COLS}


def body_of(values) -> dict[str, float]:
    return {c.lower(): v for c, v in values.items()}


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


# --- konsistensi dengan implementasi asli ----------------------------------------


def test_predictions_match_original_pipeline_on_every_test_row(model, original, trained):
    _, run_dir, _ = trained
    rows = original["test_rows"]
    ours = [model.predict(values_of(r))["label"] for r in rows.to_dict("records")]
    assert ours == list(original["pipeline"].predict(original["X_test"]))
    report = pd.read_csv(run_dir / "predictions_knn.csv", encoding="utf-8-sig")
    assert ours == list(report["kelas_prediksi"])


def test_matches_original_cli(model, original, capsys):
    spec = importlib.util.spec_from_file_location("clasify", legacy.ML_ROOT / "clasify.py")
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    for row in original["test_rows"].iloc[::97].to_dict("records"):
        values = values_of(row)
        cli.predict_one(original["pipeline"], config.FEATURE_SET, [values[c] for c in COLS])
        printed = capsys.readouterr().out
        result = model.predict(values)
        assert re.search(r">> Prediksi: (.+)", printed).group(1).strip() == result["label"]
        for vote in result["distribution"]:
            assert f"{vote['label']:<16s} {vote['share'] * 100:5.1f}%" in printed


# --- urutan fitur, preprocessing, label ------------------------------------------


def test_feature_order_follows_original_config(model):
    values = {c: float(n) for n, c in enumerate(COLS, start=1)}
    shuffled = dict(reversed(list(values.items())))
    X = model.features(shuffled)
    assert list(X.columns) == COLS == ["Ia", "Ib", "Ic", "Va", "Vb", "Vc"]
    assert X.iloc[0].tolist() == [1, 2, 3, 4, 5, 6]


def test_scaling_is_the_training_scaler(model, original):
    values = values_of(original["test_rows"].iloc[10])
    scaler = original["pipeline"].named_steps["scaler"]
    X = original["X_train"]
    np.testing.assert_allclose(scaler.mean_, X.mean().to_numpy())
    np.testing.assert_allclose(scaler.scale_, X.std(ddof=0).to_numpy())
    expected = (np.array([values[c] for c in COLS]) - scaler.mean_) / scaler.scale_
    np.testing.assert_allclose(model.predict(values)["standardized"], expected)


@pytest.mark.parametrize("feature_set", ["raw", "residual", "extended"])
def test_each_original_feature_set_keeps_its_columns(model, original, feature_set):
    variant = LoadedModel(**(vars(model) | {"feature_set": feature_set}))
    values = values_of(original["test_rows"].iloc[0])
    expected = legacy.features.build_features(pd.DataFrame([values]), feature_set)
    pd.testing.assert_frame_equal(variant.features(values), expected)


@pytest.mark.parametrize("code,label", sorted(config.FAULT_NAMES.items()))
def test_label_mapping_and_bit_order(code, label):
    result = describe(label)
    assert result["code"] == code
    assert list(result["bits"]) == ["G", "C", "B", "A"]
    assert "".join(str(b) for b in result["bits"].values()) == code
    row = pd.DataFrame([result["bits"]])
    assert legacy.data_loader.build_target(row).iloc[0] == label
    assert result["ground_involved"] == (code[0] == "1")
    assert result["phases"] == [p for p, bit in zip("ABC", code[:0:-1], strict=True) if bit == "1"]


# --- voting dan jarak ------------------------------------------------------------


def test_voting_uses_model_k_and_original_probabilities(model, original):
    values = values_of(original["test_rows"].iloc[3])
    result = model.predict(values)
    k = model.pipeline[-1].n_neighbors
    assert sum(v["count"] for v in result["distribution"]) == k
    assert sum(v["share"] for v in result["distribution"]) == pytest.approx(1)
    assert [n["used_in_vote"] for n in result["neighbors"]] == [
        i < k for i in range(len(result["neighbors"]))
    ]


def test_weighted_voting_with_larger_k(model, original):
    """Pipeline asli dengan k lain: distribusi mengikuti predict_proba berbobot."""
    from train_knn import build_pipeline

    pipeline = build_pipeline().set_params(knn__n_neighbors=7, knn__weights="distance")
    pipeline.fit(original["X_train"], original["y_train"])
    variant = LoadedModel(**(vars(model) | {"pipeline": pipeline}))
    mixed = 0
    for row in original["test_rows"].iloc[::13].to_dict("records"):
        values = values_of(row)
        result = variant.predict(values)
        proba = pipeline.predict_proba(variant.features(values))[0]
        expected = {c: p for c, p in zip(pipeline.classes_, proba, strict=True) if p > 0}
        assert {v["label"]: v["share"] for v in result["distribution"]} == pytest.approx(expected)
        assert sum(v["count"] for v in result["distribution"]) == 7
        assert result["distribution"][0]["label"] == result["label"]
        mixed += len(result["distribution"]) > 1
    assert mixed > 0


def test_distances_are_euclidean_in_scaled_space(model, original):
    values = values_of(original["test_rows"].iloc[25])
    result = model.predict(values)
    scaler = model.pipeline.named_steps["scaler"]
    training = (original["X_train"].to_numpy() - scaler.mean_) / scaler.scale_
    manual = np.sqrt(((training - result["standardized"]) ** 2).sum(axis=1))
    reported = [n["distance"] for n in result["neighbors"]]
    np.testing.assert_allclose(reported, np.sort(manual)[: len(reported)])
    assert reported == sorted(reported)


def test_neighbors_carry_real_training_rows_and_synthetic_flag(model, original):
    X, y = original["X_train"], original["y_train"]
    for index, synthetic in [(0, False), (original["n_original_train"], True)]:
        result = model.predict(values_of(X.iloc[index]))
        nearest = result["neighbors"][0]
        assert nearest["distance"] == pytest.approx(0, abs=1e-9)
        assert nearest["label"] == y.iloc[index] == result["label"]
        assert nearest["synthetic"] is synthetic
        assert nearest["values"] == body_of(values_of(X.iloc[index]))


# --- out of distribution ---------------------------------------------------------


def assess(model, values):
    result = model.predict(values)
    assessment = assess_input(model, values, result)
    return result, assessment, {w["code"] for w in warnings_for(model, assessment, result)}


def test_training_sample_is_in_distribution(model, original):
    _, assessment, codes = assess(model, values_of(original["X_train"].iloc[5]))
    assert assessment["status"] == "in_distribution"
    assert not {"out_of_range", "extreme_value", "distant_neighbor"} & codes


def test_extreme_input_is_flagged_but_class_is_not_overridden(model):
    values = dict.fromkeys(COLS, 0.0) | {"Ia": 50_000.0}
    result, assessment, codes = assess(model, values)
    assert assessment["status"] == "out_of_distribution"
    assert {"out_of_range", "extreme_value", "distant_neighbor"} <= codes
    assert result["label"] == model.pipeline.predict(model.features(values))[0]


def test_unusual_combination_within_ranges_is_flagged_by_distance(model):
    """Setiap nilai di dalam rentang, tetapi kombinasinya tidak ada di data latih."""
    ranges = model.calibration["ranges"]
    values = {c: ranges[c][1] * 0.95 for c in COLS}
    _, assessment, codes = assess(model, values)
    assert all(r["within"] for r in assessment["ranges"])
    assert assessment["distance_exceeded"] and "distant_neighbor" in codes


def test_distance_threshold_comes_from_training_data(model):
    computed = calibrate(model.pipeline, model.reference_X, model.columns)
    assert computed == model.calibration
    distances, _ = model.pipeline[-1].kneighbors(n_neighbors=1)
    assert computed["distance_threshold"] == pytest.approx(np.percentile(distances, 99))


def test_class_warnings_come_from_model_reports(model):
    info = model.class_info
    assert info["LG (B-G)"]["original_rows"] == 0
    weak = {name for name, c in info.items() if c["f1"] is not None and c["f1"] < 0.8}
    assert weak == {"LLL (A-B-C)", "LLLG (A-B-C-G)"}


# --- loader ----------------------------------------------------------------------


def test_tampered_artifact_is_not_loaded(trained):
    root, _, version = trained
    broken = clone(version)
    broken.artifact_sha256 = "0" * 64
    with pytest.raises(ModelUnavailable, match="hash"):
        load_model(broken, root)


def test_model_from_other_library_version_is_not_loaded(trained):
    root, _, version = trained
    broken = clone(version)
    broken.library_versions = broken.library_versions | {"scikit-learn": "0.0"}
    with pytest.raises(ModelUnavailable, match="versi"):
        load_model(broken, root)


def test_artifact_path_cannot_escape_root(trained):
    root, _, version = trained
    broken = clone(version)
    broken.artifact_path = "../../etc/passwd"
    with pytest.raises(ModelUnavailable):
        load_model(broken, root)


def test_bootstrap_registers_once_and_retrains_when_fingerprint_changes(
    db, trained, monkeypatch, tmp_path
):
    from app.core.config import get_settings

    settings = get_settings().model_copy(update={"artifacts_dir": str(tmp_path)})
    first = bootstrap.bootstrap(db, settings)
    assert bootstrap.bootstrap(db, settings).id == first.id
    monkeypatch.setattr(artifacts, "fingerprint", lambda: "berubah")
    second = bootstrap.bootstrap(db, settings)
    assert second.id != first.id
    current = db.scalars(select(ModelActivation).where(ModelActivation.is_current)).all()
    assert [a.model_version_id for a in current] == [second.id]
    assert db.scalar(select(func.count()).select_from(ModelActivation)) == 2


# --- API -------------------------------------------------------------------------


def test_guest_can_predict_and_nothing_is_saved(served, original, db):
    client, version = served
    values = values_of(original["test_rows"].iloc[0])
    response = client.post(URL, json=body_of(values))
    assert response.status_code == 200
    data = response.json()
    assert data["prediction"]["label"] == original["pipeline"].predict(original["X_test"])[0]
    assert data["saved"] is False and data["model"]["name"] == version.name
    assert data["input"] == body_of(values)
    # Kontrak dengan frontend: kunci nilai tetangga sama dengan kunci input.
    assert all(set(n["values"]) == set(data["input"]) for n in data["neighbors"])
    assert "confidence" not in response.text.lower()
    assert db.scalar(select(func.count()).select_from(Prediction)) == 0


def test_logged_in_user_needs_csrf_and_history_is_not_written(served, db):
    client, _ = served
    register(client)
    csrf = login(client).json()["csrf_token"]
    body = dict.fromkeys(["ia", "ib", "ic", "va", "vb", "vc"], 0.0)
    assert client.post(URL, json=body).status_code == 403
    assert client.post(URL, json=body, headers={"X-CSRF-Token": csrf}).status_code == 200
    assert db.scalar(select(func.count()).select_from(Prediction)) == 0


VALID = {"ia": 1.0, "ib": 2.0, "ic": 3.0, "va": 0.1, "vb": 0.2, "vc": 0.3}


def without_ia():
    return {k: v for k, v in VALID.items() if k != "ia"}


@pytest.mark.parametrize(
    "payload",
    [
        without_ia(),
        VALID | {"extra": 1},
        VALID | {"ia": "1.0"},
        VALID | {"ia": True},
        VALID | {"ia": None},
        VALID | {"ia": 1e7},
        VALID | {"ia": float("nan")},
        VALID | {"ia": float("inf")},
        [1, 2, 3, 4, 5, 6],
    ],
    ids=["missing", "extra", "string", "bool", "null", "huge", "nan", "inf", "array"],
)
def test_invalid_input_is_rejected(served, payload):
    client, _ = served
    response = client.post(
        URL, content=json.dumps(payload), headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_malformed_json_is_rejected(served):
    client, _ = served
    response = client.post(URL, content="{", headers={"Content-Type": "application/json"})
    assert response.status_code == 422


def test_integers_are_accepted(served):
    client, _ = served
    assert client.post(URL, json=dict.fromkeys(VALID, 0)).status_code == 200


def test_model_is_loaded_once_and_reloaded_only_on_new_activation(served, app, db, trained):
    client, _ = served
    provider = app.state.model_provider
    for _ in range(3):
        client.post(URL, json=VALID)
    assert provider.loads == 1

    replacement = clone(trained[2])
    replacement.name += "-baru"
    db.add(replacement)
    db.flush()
    current = db.scalar(select(ModelActivation).where(ModelActivation.is_current))
    current.is_current, current.deactivated_at = False, func.now()
    db.flush()
    db.add(ModelActivation(model_version_id=replacement.id))
    db.commit()
    assert client.post(URL, json=VALID).json()["model"]["name"] == replacement.name
    assert provider.loads == 2


def test_without_active_model_returns_503(client, db):
    response = client.post(URL, json=VALID)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "model_unavailable"
