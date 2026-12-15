"""Satu-satunya pintu ke kode ML asli di folder model/.

Modul asli memakai import datar (`import config`), sehingga foldernya ditambahkan ke
sys.path. Kode asli tidak diubah dan tidak ditulis ulang di backend.
"""

import sys
from pathlib import Path

from app.core.config import get_settings


def find_ml_root(configured: str = "") -> Path:
    if configured:
        return Path(configured).resolve()
    for parent in Path(__file__).resolve().parents:
        if (parent / "model" / "config.py").is_file():
            return parent
    raise RuntimeError("Folder model/ tidak ditemukan; atur ML_ROOT")


ML_ROOT = find_ml_root(get_settings().ml_root)
MODEL_DIR = ML_ROOT / "model"

# Repository asli meng-commit model/__pycache__; jangan sampai import mengubahnya.
sys.dont_write_bytecode = True

if str(MODEL_DIR) not in sys.path:
    sys.path.insert(0, str(MODEL_DIR))

import augment  # noqa: E402
import config  # noqa: E402
import data_loader  # noqa: E402
import features  # noqa: E402

__all__ = ["ML_ROOT", "MODEL_DIR", "augment", "config", "data_loader", "features"]
