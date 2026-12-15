"""Siapkan model aktif bila belum ada atau sudah tidak cocok dengan lingkungan.

python -m app.ml.bootstrap

Bukan fitur training management: hanya melatih konfigurasi bawaan repository sekali.
"""

import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.session import get_engine
from app.ml import artifacts, legacy
from app.ml.inference import LoadedModel, ModelUnavailable, current_version, load_model
from app.ml.reliability import calibrate
from app.models import ModelActivation, ModelVersion, TrainingRecord

_CSV = "utf-8-sig"


def _read_reports(run_dir: Path) -> dict:
    summary = pd.read_csv(run_dir / "summary.csv", encoding=_CSV).iloc[0]
    report = pd.read_csv(run_dir / "classification_report_knn.csv", encoding=_CSV, index_col=0)
    distribution = pd.read_csv(run_dir / "class_distribution.csv", encoding=_CSV, index_col=0)
    classes = {
        label: {
            "original_rows": int(row["jumlah_data_asli"]),
            "f1": float(report.loc[label, "f1-score"]) if label in report.index else None,
            "test_support": int(row["jumlah_test"]),
        }
        for label, row in distribution.iterrows()
    }
    return {
        "test_accuracy": float(summary["akurasi_test"]),
        "test_f1_macro": float(summary["f1_macro_test"]),
        "cv_f1_macro": float(summary["f1_macro_cv"]),
        "n_train": int(summary["n_train"]),
        "n_test": int(summary["n_test"]),
        "classes": classes,
    }


def _train(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        result_file = Path(tmp) / "run_dir"
        subprocess.run(
            [sys.executable, "-m", "app.ml.train_runner", str(root), str(result_file)],
            check=True,
            cwd=Path(__file__).resolve().parents[2],
        )
        return Path(result_file.read_text(encoding="utf-8"))


def _build_version(root: Path, run_dir: Path) -> ModelVersion:
    model_path = run_dir / artifacts.MODEL_FILE
    reference_path = run_dir / artifacts.REFERENCE_FILE
    version = ModelVersion(
        name=f"knn-{legacy.config.FEATURE_SET}-{run_dir.name}",
        algorithm="knn",
        feature_set=legacy.config.FEATURE_SET,
        params={
            "augment": legacy.config.AUGMENT,
            "fingerprint": artifacts.fingerprint(),
            "reference_sha256": artifacts.sha256_file(reference_path),
        },
        metrics=_read_reports(run_dir),
        library_versions=artifacts.library_versions(),
        artifact_path=model_path.relative_to(root).as_posix(),
        artifact_sha256=artifacts.sha256_file(model_path),
        dataset_sha256=artifacts.dataset_sha256(),
    )
    # Ambang peringatan diturunkan dari data latih model ini, bukan angka tetap.
    loaded = load_model(version, root, require_calibration=False)
    knn = loaded.pipeline[-1]
    version.params = version.params | {
        "n_neighbors": knn.n_neighbors,
        "weights": knn.weights,
        "metric": knn.metric,
        "calibration": calibrate(loaded.pipeline, loaded.reference_X, loaded.columns),
    }
    return version


def _is_usable(version: ModelVersion, root: Path) -> bool:
    if version.params.get("fingerprint") != artifacts.fingerprint():
        return False
    try:
        load_model(version, root)
    except ModelUnavailable:
        return False
    return True


def bootstrap(db: Session, settings: Settings) -> LoadedModel:
    root = artifacts.artifacts_root(settings)
    current = current_version(db)
    if current is not None and _is_usable(current, root):
        print(f"Model aktif masih sesuai: {current.name}")
        return load_model(current, root)

    record = TrainingRecord(
        status="running",
        requested_config={"source": "bootstrap", "feature_set": legacy.config.FEATURE_SET},
        started_at=datetime.now(UTC),
    )
    db.add(record)
    db.commit()
    try:
        version = _build_version(root, _train(root))
    except Exception as exc:
        record.status, record.error = "failed", type(exc).__name__
        record.finished_at = datetime.now(UTC)
        db.commit()
        raise

    db.add(version)
    db.flush()
    for activation in db.query(ModelActivation).filter(ModelActivation.is_current):
        activation.is_current, activation.deactivated_at = False, datetime.now(UTC)
    db.flush()
    db.add(ModelActivation(model_version_id=version.id))
    record.status, record.model_version_id = "succeeded", version.id
    record.finished_at = datetime.now(UTC)
    db.commit()
    print(f"Model baru aktif: {version.name}")
    return load_model(version, root)


if __name__ == "__main__":
    with Session(get_engine(), expire_on_commit=False) as session:
        bootstrap(session, get_settings())
