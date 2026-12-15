import uuid

from pydantic import BaseModel, ConfigDict, Field

# Batas teknis agar perhitungan jarak tidak overflow; bukan batas fisik.
MEASUREMENT_LIMIT = 1_000_000.0


def _measurement():
    return Field(ge=-MEASUREMENT_LIMIT, le=MEASUREMENT_LIMIT, allow_inf_nan=False)


class PredictionRequest(BaseModel):
    # strict: string dan boolean tidak diam-diam dikonversi menjadi angka.
    model_config = ConfigDict(extra="forbid", strict=True)

    ia: float = _measurement()
    ib: float = _measurement()
    ic: float = _measurement()
    va: float = _measurement()
    vb: float = _measurement()
    vc: float = _measurement()


class Fault(BaseModel):
    label: str
    code: str
    bits: dict[str, int]
    ground_involved: bool
    phases: list[str]


class RangeCheck(BaseModel):
    feature: str
    value: float
    min: float
    max: float
    within: bool


class Outlier(BaseModel):
    feature: str
    z: float


class InputAssessment(BaseModel):
    status: str
    ranges: list[RangeCheck]
    standardized_outliers: list[Outlier]
    nearest_distance: float
    distance_threshold: float
    distance_exceeded: bool


class Vote(BaseModel):
    label: str
    count: int
    share: float


class Voting(BaseModel):
    k: int
    weights: str
    distribution: list[Vote]


class Neighbor(BaseModel):
    rank: int
    label: str
    distance: float
    used_in_vote: bool
    synthetic: bool
    values: dict[str, float]


class Warning(BaseModel):
    code: str
    message: str


class ModelInfo(BaseModel):
    name: str
    feature_set: str
    metric: str


class PredictionResponse(BaseModel):
    prediction: Fault
    input: dict[str, float]
    input_assessment: InputAssessment
    voting: Voting
    neighbors: list[Neighbor]
    warnings: list[Warning]
    explanation: list[str]
    model: ModelInfo
    saved: bool
    id: uuid.UUID | None  # id riwayat; null untuk guest


class PreviewRow(BaseModel):
    row: int
    values: dict[str, str]
    error: str | None


class RowError(BaseModel):
    row: int
    error: str


class BatchValidation(BaseModel):
    delimiter: str
    columns: list[str]
    ignored_columns: list[str]
    total_rows: int
    valid_rows: int
    invalid_rows: int
    preview: list[PreviewRow]
    errors: list[RowError]


class BatchRow(BaseModel):
    """Baris gagal hanya berisi row dan error."""

    row: int
    input: dict[str, float] | None = None
    prediction: Fault | None = None
    input_status: str | None = None
    nearest_distance: float | None = None
    warnings: list[Warning] = []
    explanation: list[str] = []
    error: str | None = None


class LabelCount(BaseModel):
    label: str
    count: int


class BatchSummary(BaseModel):
    total_rows: int
    succeeded_rows: int
    failed_rows: int
    in_distribution: int
    out_of_distribution: int
    rows_with_warnings: int
    distribution: list[LabelCount]


class BatchResponse(BaseModel):
    filename: str
    ignored_columns: list[str]
    summary: BatchSummary
    rows: list[BatchRow]
    model: ModelInfo
    saved: bool
    id: uuid.UUID | None
