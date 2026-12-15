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


def _meaning(fault: dict) -> str:
    phases, ground = fault["phases"], fault["ground_involved"]
    if not phases:
        return "tidak ada gangguan"
    names = "-".join(phases)
    kind = {1: "satu fasa", 2: "dua fasa", 3: "tiga fasa"}[len(phases)]
    if len(phases) == 2 and not ground:
        return f"gangguan antar fasa {names}"
    target = " ke tanah" if ground else ""
    return f"gangguan {kind}{target} pada fasa {names}"


def explain(fault: dict, result: dict, assessment: dict, k: int) -> list[str]:
    """Kalimat penjelasan dari bit label, voting, dan penilaian input. Tanpa skor tambahan."""
    votes = next(v["count"] for v in result["distribution"] if v["label"] == fault["label"])
    bits = "".join(str(fault["bits"][column]) for column in legacy.config.LABEL_COLS)
    validity = (
        "Input berada dalam sebaran data latih, tetapi itu tidak menjamin kelasnya benar."
        if assessment["status"] == "in_distribution"
        else "Input berada di luar sebaran data latih, sehingga kelas ini kurang dapat diandalkan."
    )
    return [
        f"Menurut penamaan label dataset, {fault['label']} (bit G C B A = {bits}) berarti "
        f"{_meaning(fault)}.",
        f"Kelas ini dipilih KNN: {votes} dari {k} tetangga terdekat yang ikut memilih berlabel "
        f"sama; jarak tetangga terdekat {assessment['nearest_distance']:.4g}.",
        validity,
        "Ini hasil klasifikasi model, bukan konfirmasi kondisi jaringan listrik.",
    ]
