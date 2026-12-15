"""Memuat model aktif (sekali, di-cache) dan menjalankan prediksi."""

import logging
import threading
import uuid
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ml import artifacts, legacy
from app.models import ModelActivation, ModelVersion

logger = logging.getLogger("phaseguard.ml")

# Tetangga yang ditampilkan untuk inspeksi. Tidak memengaruhi prediksi.
INSPECTION_NEIGHBORS = 5


class ModelUnavailable(Exception):
    pass


@dataclass(frozen=True)
class LoadedModel:
    id: uuid.UUID | None
    name: str
    feature_set: str
    pipeline: Pipeline
    columns: list[str]  # urutan fitur yang diharapkan pipeline
    reference_X: np.ndarray  # fitur latih belum diskalakan
    reference_y: np.ndarray
    reference_synthetic: np.ndarray
    calibration: dict
    class_info: dict

    def features(self, values: dict[str, float]) -> pd.DataFrame:
        """values memakai nama kolom asli (Ia..Vc); urutan ditentukan config asli."""
        raw = pd.DataFrame(
            [[values[c] for c in legacy.config.FEATURE_COLS]], columns=legacy.config.FEATURE_COLS
        )
        return legacy.features.build_features(raw, self.feature_set)

    def predict(self, values: dict[str, float]) -> dict:
        return self.predict_many([values])[0]

    def predict_many(self, rows: list[dict[str, float]]) -> list[dict]:
        """Satu jalur untuk prediksi tunggal dan batch, dihitung sekaligus (vektor)."""
        raw = pd.DataFrame(
            [[row[c] for c in legacy.config.FEATURE_COLS] for row in rows],
            columns=legacy.config.FEATURE_COLS,
        )
        X = legacy.features.build_features(raw, self.feature_set)
        knn = self.pipeline[-1]
        labels = self.pipeline.predict(X)
        probabilities = self.pipeline.predict_proba(X)

        scaled = self.pipeline[:-1].transform(X)
        count = min(max(knn.n_neighbors, INSPECTION_NEIGHBORS), knn.n_samples_fit_)
        distances, indices = knn.kneighbors(scaled, n_neighbors=count)
        return [
            self._result(
                str(labels[i]),
                dict(zip(knn.classes_, probabilities[i], strict=True)),
                scaled[i],
                distances[i],
                indices[i],
                knn.n_neighbors,
            )
            for i in range(len(rows))
        ]

    def _result(self, label, shares, standardized, distances, indices, k) -> dict:
        neighbors = []
        for rank, (distance, i) in enumerate(zip(distances, indices, strict=True), start=1):
            row = dict(zip(self.columns, self.reference_X[i], strict=True))
            neighbors.append(
                {
                    "rank": rank,
                    "label": str(self.reference_y[i]),
                    "distance": float(distance),
                    "used_in_vote": rank <= k,
                    "synthetic": bool(self.reference_synthetic[i]),
                    "values": {c.lower(): float(row[c]) for c in legacy.config.FEATURE_COLS},
                }
            )

        votes = Counter(n["label"] for n in neighbors if n["used_in_vote"])
        distribution = [
            {"label": name, "count": votes[name], "share": float(shares[name])}
            for name in sorted(votes, key=lambda n: (-shares[n], n))
        ]
        return {
            "label": label,
            "standardized": standardized,
            "distribution": distribution,
            "neighbors": neighbors,
        }


def _resolve(root: Path, relative: str) -> Path:
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ModelUnavailable("path artefak di luar folder artefak")
    return path


def load_model(version: ModelVersion, root: Path, require_calibration: bool = True) -> LoadedModel:
    """Muat artefak setelah hash dan versi library diverifikasi."""
    model_path = _resolve(root, version.artifact_path)
    reference_path = model_path.with_name(artifacts.REFERENCE_FILE)
    try:
        if version.library_versions != artifacts.library_versions():
            raise ModelUnavailable("versi library berbeda dengan saat training")
        # joblib memakai pickle: file hanya dimuat bila hash-nya cocok dengan registry.
        if artifacts.sha256_file(model_path) != version.artifact_sha256:
            raise ModelUnavailable("hash model tidak cocok")
        if artifacts.sha256_file(reference_path) != version.params["reference_sha256"]:
            raise ModelUnavailable("hash data referensi tidak cocok")
        pipeline = joblib.load(model_path)
        with np.load(reference_path, allow_pickle=False) as data:
            reference_X, reference_y = data["X"], data["y"]
            synthetic, columns = data["synthetic"], [str(c) for c in data["columns"]]
    except (OSError, KeyError, ValueError) as exc:
        raise ModelUnavailable(f"artefak tidak terbaca ({type(exc).__name__})") from exc

    # Scaler dan KNN berada dalam satu Pipeline; pastikan cocok dengan fitur sekarang.
    probe = legacy.features.build_features(
        pd.DataFrame(columns=legacy.config.FEATURE_COLS, dtype=float), version.feature_set
    )
    scaler = pipeline.named_steps["scaler"]
    if list(scaler.feature_names_in_) != list(probe.columns) or columns != list(probe.columns):
        raise ModelUnavailable("urutan fitur model tidak cocok")
    if pipeline[-1].n_samples_fit_ != len(reference_y):
        raise ModelUnavailable("data referensi tidak cocok dengan model")
    calibration = version.params.get("calibration")
    if require_calibration and not calibration:
        raise ModelUnavailable("kalibrasi tidak ada")

    return LoadedModel(
        id=version.id,
        name=version.name,
        feature_set=version.feature_set,
        pipeline=pipeline,
        columns=columns,
        reference_X=reference_X,
        reference_y=reference_y,
        reference_synthetic=synthetic,
        calibration=calibration or {},
        class_info=version.metrics.get("classes", {}),
    )


def current_version(db: Session) -> ModelVersion | None:
    return db.scalar(select(ModelVersion).join(ModelActivation).where(ModelActivation.is_current))


class ModelProvider:
    """Cache model per proses. Dimuat ulang hanya bila versi aktif berganti."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.loads = 0
        self._model: LoadedModel | None = None
        self._lock = threading.Lock()

    def get(self, db: Session) -> LoadedModel:
        active_id = db.scalar(
            select(ModelActivation.model_version_id).where(ModelActivation.is_current)
        )
        if active_id is None:
            raise ModelUnavailable("belum ada model aktif")
        with self._lock:
            if self._model is None or self._model.id != active_id:
                self._model = load_model(db.get(ModelVersion, active_id), self.root)
                self.loads += 1
                logger.info("Model dimuat: %s", self._model.name)
            return self._model
