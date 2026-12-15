"""Prediksi tunggal dan batch.

Penyimpanan hanya terjadi bila `owner_id` diberikan. Nilai itu berasal dari sesi yang
sudah divalidasi (lihat router), tidak pernah dari isi request.
"""

import logging
import re
import time
import uuid
from collections import Counter
from datetime import UTC, datetime

from sqlalchemy import insert
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.ml import legacy
from app.ml.faults import describe, explain
from app.ml.inference import LoadedModel, ModelProvider, ModelUnavailable
from app.ml.reliability import assess_input, warnings_for
from app.models import BatchPrediction, BatchPredictionItem, Prediction
from app.schemas.inference import (
    BatchResponse,
    BatchValidation,
    PredictionRequest,
    PredictionResponse,
)
from app.services.csv_input import ParsedCsv

logger = logging.getLogger("phaseguard.prediction")

PREVIEW_ROWS = 10


def _load(db: Session, provider: ModelProvider) -> LoadedModel:
    try:
        return provider.get(db)
    except ModelUnavailable as exc:
        logger.error("Model tidak tersedia: %s", exc)
        raise AppError(503, "model_unavailable", "Model belum tersedia.") from exc


def _model_info(model: LoadedModel) -> dict:
    metric = model.pipeline[-1].metric
    return {"name": model.name, "feature_set": model.feature_set, "metric": metric}


def _judge(model: LoadedModel, values: dict[str, float], result: dict) -> dict:
    """Kelas, penilaian input, peringatan, dan penjelasan untuk satu hasil."""
    assessment = assess_input(model, values, result)
    fault = describe(result["label"])
    return {
        "prediction": fault,
        "input_assessment": assessment,
        "warnings": warnings_for(model, assessment, result),
        "explanation": explain(fault, result, assessment, model.pipeline[-1].n_neighbors),
    }


def _lower(values: dict[str, float]) -> dict[str, float]:
    return {column.lower(): value for column, value in values.items()}


def predict(
    db: Session,
    provider: ModelProvider,
    request: PredictionRequest,
    owner_id: uuid.UUID | None,
) -> PredictionResponse:
    start = time.perf_counter()
    model = _load(db, provider)

    submitted = request.model_dump()
    # Pemetaan eksplisit nama field API ke kolom asli; urutan mengikuti config asli.
    values = {column: submitted[column.lower()] for column in legacy.config.FEATURE_COLS}
    result = model.predict(values)
    judged = _judge(model, values, result)

    record_id = None
    if owner_id is not None:
        record = Prediction(
            user_id=owner_id,
            model_version_id=model.id,
            **submitted,
            label=result["label"],
            code=judged["prediction"]["code"],
            votes=result["distribution"],
            neighbors=result["neighbors"],
            warnings=[w["code"] for w in judged["warnings"]],
        )
        db.add(record)
        db.commit()
        record_id = record.id

    logger.info(
        "prediksi label=%s status=%s disimpan=%s model=%s (%.1f ms)",
        result["label"],
        judged["input_assessment"]["status"],
        record_id is not None,
        model.name,
        (time.perf_counter() - start) * 1000,
    )
    knn = model.pipeline[-1]
    return PredictionResponse(
        **judged,
        input=submitted,
        voting={
            "k": knn.n_neighbors,
            "weights": knn.weights,
            "distribution": result["distribution"],
        },
        neighbors=result["neighbors"],
        model=_model_info(model),
        saved=record_id is not None,
        id=record_id,
    )


def validate_batch(parsed: ParsedCsv) -> BatchValidation:
    errors = [{"row": r.number, "error": r.error} for r in parsed.rows if r.error]
    return BatchValidation(
        delimiter=parsed.delimiter,
        columns=parsed.columns,
        ignored_columns=parsed.ignored_columns,
        total_rows=len(parsed.rows),
        valid_rows=len(parsed.rows) - len(errors),
        invalid_rows=len(errors),
        preview=[
            {"row": r.number, "values": _lower(r.raw), "error": r.error}
            for r in parsed.rows[:PREVIEW_ROWS]
        ],
        errors=errors,
    )


def clean_filename(name: str) -> str:
    base = re.split(r"[\\/]", name)[-1]
    base = "".join(c for c in base if c.isprintable()).strip()
    return base[:255] or "upload.csv"


def predict_batch(
    db: Session,
    provider: ModelProvider,
    parsed: ParsedCsv,
    filename: str,
    owner_id: uuid.UUID | None,
) -> BatchResponse:
    start = time.perf_counter()
    valid = [r for r in parsed.rows if r.values is not None]
    if not valid:
        raise AppError(422, "no_valid_rows", "Tidak ada baris yang valid untuk diprediksi.")
    model = _load(db, provider)
    results = dict(
        zip(
            (r.number for r in valid),
            model.predict_many([r.values for r in valid]),
            strict=True,
        )
    )

    rows = []
    for row in parsed.rows:
        if row.values is None:
            rows.append({"row": row.number, "error": row.error})
            continue
        judged = _judge(model, row.values, results[row.number])
        assessment = judged.pop("input_assessment")
        rows.append(
            {
                "row": row.number,
                "input": _lower(row.values),
                "input_status": assessment["status"],
                "nearest_distance": assessment["nearest_distance"],
                **judged,
            }
        )

    done = [r for r in rows if "error" not in r]
    labels = Counter(r["prediction"]["label"] for r in done)
    status = Counter(r["input_status"] for r in done)
    summary = {
        "total_rows": len(rows),
        "succeeded_rows": len(done),
        "failed_rows": len(rows) - len(done),
        "in_distribution": status["in_distribution"],
        "out_of_distribution": status["out_of_distribution"],
        "rows_with_warnings": sum(1 for r in done if r["warnings"]),
        "distribution": [
            {"label": label, "count": count}
            for label, count in sorted(labels.items(), key=lambda i: (-i[1], i[0]))
        ],
    }

    batch_id = None
    if owner_id is not None:
        batch_id = _save_batch(db, owner_id, model, filename, summary, rows)

    logger.info(
        "batch baris=%d gagal=%d disimpan=%s model=%s (%.1f ms)",
        summary["total_rows"],
        summary["failed_rows"],
        batch_id is not None,
        model.name,
        (time.perf_counter() - start) * 1000,
    )
    return BatchResponse(
        filename=filename,
        ignored_columns=parsed.ignored_columns,
        summary=summary,
        rows=rows,
        model=_model_info(model),
        saved=batch_id is not None,
        id=batch_id,
    )


def _save_batch(db, owner_id, model, filename, summary, rows) -> uuid.UUID:
    """Batch dan seluruh barisnya disimpan dalam satu transaksi."""
    batch = BatchPrediction(
        user_id=owner_id,
        model_version_id=model.id,
        filename=filename,
        status="completed",
        total_rows=summary["total_rows"],
        succeeded_rows=summary["succeeded_rows"],
        failed_rows=summary["failed_rows"],
        completed_at=datetime.now(UTC),
    )
    db.add(batch)
    db.flush()
    empty = dict.fromkeys(_lower(dict.fromkeys(legacy.config.FEATURE_COLS)))
    db.execute(
        insert(BatchPredictionItem),
        [
            {
                "batch_id": batch.id,
                "row_number": r["row"],
                **(r.get("input") or empty),
                "label": r["prediction"]["label"] if "prediction" in r else None,
                "code": r["prediction"]["code"] if "prediction" in r else None,
                "warnings": [w["code"] for w in r["warnings"]] if "warnings" in r else None,
                "error": r.get("error"),
            }
            for r in rows
        ],
    )
    db.commit()
    return batch.id
