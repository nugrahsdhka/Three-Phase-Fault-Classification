"""Jalankan training ASLI (model/main.py) di proses terpisah.

python -m app.ml.train_runner OUTPUT_DIR RESULT_FILE

Proses terpisah karena main.py mengubah config.OUTPUT_DIR dan sys.stdout.
"""

import sys
from pathlib import Path

import numpy as np

from app.ml import legacy
from app.ml.artifacts import REFERENCE_FILE


def run(output_dir: str, result_file: str) -> None:
    # Harus diatur sebelum `import main`, yang membaca OUTPUT_DIR saat di-import.
    legacy.config.OUTPUT_DIR = output_dir
    import main as original_main

    original_main.main()
    run_dir = Path(legacy.config.OUTPUT_DIR)

    # Data latih dengan urutan yang sama persis (get_split deterministik), untuk
    # menampilkan tetangga. Baris setelah data asli adalah hasil rotasi fasa.
    data = legacy.data_loader
    df = data.load_data()
    X_train, _, y_train, _ = data.get_split(df)
    original_train, _ = data.train_test_split(
        df,
        test_size=legacy.config.TEST_SIZE,
        random_state=legacy.config.RANDOM_STATE,
        stratify=data.build_target(df),
    )
    np.savez_compressed(
        run_dir / REFERENCE_FILE,
        X=X_train.to_numpy(dtype=np.float64),
        columns=np.array(X_train.columns, dtype=str),
        y=np.array(y_train, dtype=str),
        synthetic=np.arange(len(X_train)) >= len(original_train),
    )
    Path(result_file).write_text(str(run_dir), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
