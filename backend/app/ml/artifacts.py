"""Lokasi artefak, hash, dan sidik jari lingkungan training."""

import hashlib
import platform
from importlib.metadata import version
from pathlib import Path

from app.core.config import Settings
from app.ml import legacy

MODEL_FILE = "knn_model.joblib"
REFERENCE_FILE = "reference.npz"

# File asli yang menentukan isi model.
_CODE_FILES = (
    "augment.py",
    "config.py",
    "data_loader.py",
    "evaluate.py",
    "features.py",
    "logger.py",
    "main.py",
    "train_knn.py",
)
_LIBRARIES = ("numpy", "pandas", "scikit-learn", "joblib")


def artifacts_root(settings: Settings) -> Path:
    if settings.artifacts_dir:
        return Path(settings.artifacts_dir).resolve()
    # /output sudah masuk .gitignore.
    return legacy.ML_ROOT / "output"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def library_versions() -> dict[str, str]:
    major_minor = ".".join(platform.python_version_tuple()[:2])
    return {"python": major_minor} | {name: version(name) for name in _LIBRARIES}


def dataset_sha256() -> str:
    return sha256_file(Path(legacy.config.DATA_PATH))


def fingerprint() -> str:
    """Berubah bila dataset, kode ML, atau versi library berubah."""
    digest = hashlib.sha256()
    for name in _CODE_FILES:
        # Akhir baris dinormalkan agar checkout Windows dan Linux sama.
        content = (legacy.MODEL_DIR / name).read_bytes().replace(b"\r\n", b"\n")
        digest.update(name.encode() + content)
    digest.update(Path(legacy.config.DATA_PATH).read_bytes().replace(b"\r\n", b"\n"))
    digest.update(repr(sorted(library_versions().items())).encode())
    return digest.hexdigest()
