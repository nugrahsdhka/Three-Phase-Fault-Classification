import logging
import time

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.ml import legacy
from app.ml.faults import describe
from app.ml.inference import ModelProvider, ModelUnavailable
from app.ml.reliability import assess_input, warnings_for
from app.schemas.inference import PredictionRequest, PredictionResponse

logger = logging.getLogger("phaseguard.prediction")


def predict(db: Session, provider: ModelProvider, request: PredictionRequest) -> PredictionResponse:
    start = time.perf_counter()
    try:
        model = provider.get(db)
    except ModelUnavailable as exc:
        logger.error("Model tidak tersedia: %s", exc)
        raise AppError(503, "model_unavailable", "Model belum tersedia.") from exc

    submitted = request.model_dump()
    # Pemetaan eksplisit nama field API ke kolom asli; urutan mengikuti config asli.
    values = {column: submitted[column.lower()] for column in legacy.config.FEATURE_COLS}
    result = model.predict(values)
    assessment = assess_input(model, values, result)
    knn = model.pipeline[-1]

    logger.info(
        "prediksi label=%s status=%s model=%s (%.1f ms)",
        result["label"],
        assessment["status"],
        model.name,
        (time.perf_counter() - start) * 1000,
    )
    return PredictionResponse(
        prediction=describe(result["label"]),
        input=submitted,
        input_assessment=assessment,
        voting={
            "k": knn.n_neighbors,
            "weights": knn.weights,
            "distribution": result["distribution"],
        },
        neighbors=result["neighbors"],
        warnings=warnings_for(model, assessment, result),
        model={"name": model.name, "feature_set": model.feature_set, "metric": knn.metric},
        saved=False,
    )
