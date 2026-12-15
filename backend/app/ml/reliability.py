"""Penilaian input dan peringatan. Terpisah dari hasil klasifikasi.

Tidak ada skor keyakinan, dan hasil klasifikasi tidak pernah diubah di sini.
"""

import numpy as np
from sklearn.pipeline import Pipeline

from app.ml import legacy

# Aturan |z| > 4 berasal dari clasify.py asli.
Z_LIMIT = 4.0
# Pilihan desain: tetangga terdekat dianggap jauh bila melebihi persentil ini dari
# jarak tetangga terdekat antar sampel latih (leave-one-out).
DISTANCE_PERCENTILE = 99.0
# Pilihan desain: kelas dengan F1 uji di bawah nilai ini diberi peringatan.
LOW_F1 = 0.8


def calibrate(pipeline: Pipeline, reference_X: np.ndarray, columns: list[str]) -> dict:
    """Hitung rentang input dan ambang jarak dari data latih."""
    # kneighbors tanpa X mengecualikan titik itu sendiri.
    distances, _ = pipeline[-1].kneighbors(n_neighbors=1)
    ranges = {}
    for name in legacy.config.FEATURE_COLS:
        column = reference_X[:, columns.index(name)]
        ranges[name] = [float(column.min()), float(column.max())]
    return {
        "ranges": ranges,
        "distance_percentile": DISTANCE_PERCENTILE,
        "distance_threshold": float(np.percentile(distances[:, 0], DISTANCE_PERCENTILE)),
    }


def assess_input(model, values: dict[str, float], result: dict) -> dict:
    ranges = []
    for name in legacy.config.FEATURE_COLS:
        low, high = model.calibration["ranges"][name]
        ranges.append(
            {
                "feature": name,
                "value": values[name],
                "min": low,
                "max": high,
                "within": low <= values[name] <= high,
            }
        )
    outliers = [
        {"feature": name, "z": float(z)}
        for name, z in zip(model.columns, result["standardized"], strict=True)
        if abs(z) > Z_LIMIT
    ]
    nearest = result["neighbors"][0]["distance"]
    threshold = model.calibration["distance_threshold"]
    far = nearest > threshold
    outside = far or bool(outliers) or not all(r["within"] for r in ranges)
    return {
        "status": "out_of_distribution" if outside else "in_distribution",
        "ranges": ranges,
        "standardized_outliers": outliers,
        "nearest_distance": nearest,
        "distance_threshold": threshold,
        "distance_exceeded": far,
    }


def warnings_for(model, assessment: dict, result: dict) -> list[dict[str, str]]:
    warnings = []

    def add(code: str, message: str) -> None:
        warnings.append({"code": code, "message": message})

    outside = [r["feature"] for r in assessment["ranges"] if not r["within"]]
    if outside:
        add("out_of_range", f"{', '.join(outside)} di luar rentang data latih.")
    if assessment["standardized_outliers"]:
        names = ", ".join(o["feature"] for o in assessment["standardized_outliers"])
        add("extreme_value", f"{names} berjarak lebih dari {Z_LIMIT:g} simpangan baku.")
    if assessment["distance_exceeded"]:
        add(
            "distant_neighbor",
            "Tetangga terdekat lebih jauh daripada yang lazim di data latih. "
            "Kelas tetap dipilih dari tetangga itu, sehingga bisa saja keliru.",
        )

    label = result["label"]
    others = sorted({n["label"] for n in result["neighbors"]} - {label})
    if others:
        add(
            "mixed_neighborhood",
            f"Di antara {len(result['neighbors'])} tetangga terdekat ada kelas lain: "
            f"{', '.join(others)}.",
        )

    info = model.class_info.get(label, {})
    if info.get("original_rows") == 0:
        add(
            "augmented_only_class",
            "Kelas ini tidak punya data asli; hanya dipelajari dari hasil rotasi fasa.",
        )
    if info.get("f1") is not None and info["f1"] < LOW_F1:
        add("low_class_f1", f"Pada data uji, F1 kelas ini hanya {info['f1']:.2f}.")
    return warnings
