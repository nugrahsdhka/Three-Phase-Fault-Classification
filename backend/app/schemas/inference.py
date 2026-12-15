from pydantic import BaseModel, ConfigDict, Field

# Batas teknis agar perhitungan jarak tidak overflow; bukan batas fisik.
_LIMIT = 1_000_000.0


def _measurement():
    return Field(ge=-_LIMIT, le=_LIMIT, allow_inf_nan=False)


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
    model: ModelInfo
    saved: bool
