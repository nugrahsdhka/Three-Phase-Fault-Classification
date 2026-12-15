"""Penjelasan kelas, diturunkan hanya dari mapping asli (model/config.py)."""

from app.ml import legacy


def describe(label: str) -> dict:
    code = next(code for code, name in legacy.config.FAULT_NAMES.items() if name == label)
    bits = {column: int(bit) for column, bit in zip(legacy.config.LABEL_COLS, code, strict=True)}
    return {
        "label": label,
        "code": code,
        "bits": bits,
        "ground_involved": bool(bits["G"]),
        "phases": [phase for phase in ("A", "B", "C") if bits[phase]],
    }
