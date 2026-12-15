"""Baca dan validasi CSV untuk prediksi batch. Tidak menyentuh database maupun model.

Format dataset asli (G,C,B,A,Ia,Ib,Ic,Va,Vb,Vc) diterima apa adanya: kolom selain enam
pengukuran diabaikan. CSV bertitik koma atau tab dengan desimal koma juga diterima.
"""

import csv
import io
import re
from dataclasses import dataclass

from app.core.errors import AppError
from app.ml import legacy
from app.schemas.inference import MEASUREMENT_LIMIT

MAX_BYTES = 2 * 1024 * 1024
MAX_ROWS = 10_000
_DELIMITERS = (",", ";", "\t")
_NUMBER = re.compile(r"[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?")


@dataclass(frozen=True)
class Row:
    number: int  # nomor baris di file; header = baris 1
    raw: dict[str, str]  # teks asli keenam pengukuran
    values: dict[str, float] | None  # kunci nama kolom asli (Ia..Vc)
    error: str | None


@dataclass(frozen=True)
class ParsedCsv:
    delimiter: str
    columns: list[str]
    ignored_columns: list[str]
    rows: list[Row]


def _invalid(code: str, message: str, status: int = 422) -> AppError:
    return AppError(status, code, message)


def too_large() -> AppError:
    return _invalid("file_too_large", f"Ukuran file melebihi {MAX_BYTES // 1024 // 1024} MB.", 413)


def _split_header(line: str) -> tuple[str, list[str]]:
    """Pilih pemisah yang menghasilkan kolom pengukuran terbanyak; seri dimenangkan koma."""
    wanted = {name.lower() for name in legacy.config.FEATURE_COLS}
    candidates = []
    for delimiter in _DELIMITERS:
        header = next(csv.reader([line], delimiter=delimiter), [])
        found = len(wanted & {h.strip().lower() for h in header})
        candidates.append((found, len(header) > 1, delimiter, header))
    best = max(candidates, key=lambda c: c[:2])
    return best[2], best[3]


def _cell(text: str, name: str, delimiter: str) -> float:
    text = text.strip()
    if not text:
        raise ValueError(f"{name} kosong")
    # Pada CSV berpemisah koma, "1,234" ambigu (ribuan atau desimal), jadi ditolak.
    if delimiter != ",":
        text = text.replace(",", ".", 1)
    if not _NUMBER.fullmatch(text):
        raise ValueError(f"{name} bukan angka")
    value = float(text)
    if abs(value) > MEASUREMENT_LIMIT:
        raise ValueError(f"{name} di luar batas ±{MEASUREMENT_LIMIT:,.0f}".replace(",", "."))
    return value


def parse(content: bytes) -> ParsedCsv:
    if len(content) > MAX_BYTES:
        raise too_large()
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise _invalid("invalid_csv", "File harus berupa CSV berenkode UTF-8.") from exc
    if "\x00" in text:
        raise _invalid("invalid_csv", "File bukan CSV teks.")
    if not text.strip():
        raise _invalid("empty_file", "File kosong.")

    delimiter, header = _split_header(text.splitlines()[0])
    names = [h.strip() for h in header]
    lowered = [n.lower() for n in names]
    required = legacy.config.FEATURE_COLS
    missing = [c for c in required if c.lower() not in lowered]
    if missing:
        raise _invalid("missing_columns", f"Kolom wajib tidak ada: {', '.join(missing)}.")
    duplicated = [c for c in required if lowered.count(c.lower()) > 1]
    if duplicated:
        raise _invalid("duplicate_columns", f"Kolom ganda: {', '.join(duplicated)}.")
    positions = {c: lowered.index(c.lower()) for c in required}

    rows: list[Row] = []
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)
    try:
        next(reader)
        for cells in reader:
            if not any(cell.strip() for cell in cells):
                continue
            if len(rows) == MAX_ROWS:
                raise _invalid("too_many_rows", f"Maksimal {MAX_ROWS} baris data per file.")
            number = reader.line_num
            raw = {c: cells[i][:64] if i < len(cells) else "" for c, i in positions.items()}
            values, error = None, None
            if len(cells) != len(header):
                error = f"Jumlah kolom {len(cells)}, seharusnya {len(header)}"
            else:
                try:
                    values = {c: _cell(cells[i], c, delimiter) for c, i in positions.items()}
                except ValueError as exc:
                    error = str(exc)
            rows.append(Row(number, raw, values, error))
    except csv.Error as exc:
        raise _invalid(
            "invalid_csv", f"Struktur CSV rusak di sekitar baris {reader.line_num}."
        ) from exc
    if not rows:
        raise _invalid("no_data_rows", "File hanya berisi header, tanpa baris data.")

    wanted = {c.lower() for c in required}
    ignored = [n for n in names if n and n.lower() not in wanted]
    return ParsedCsv(delimiter, [n for n in names if n], ignored, rows)
