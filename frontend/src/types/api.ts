// Cerminan schema backend (app/schemas dan app/core/errors.py).

export interface Liveness {
  status: "ok";
  version: string;
}

export interface Readiness {
  status: "ok" | "unavailable";
  database: "ok" | "unavailable";
}

export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
    details: { field: string; message: string }[];
    request_id: string;
  };
}

export interface User {
  id: string;
  email: string;
  role: "user" | "admin";
}

export interface SessionResponse {
  user: User;
  csrf_token: string;
}

export interface Prediction {
  id: string;
  ia: number;
  ib: number;
  ic: number;
  va: number;
  vb: number;
  vc: number;
  label: string;
  code: string;
  created_at: string;
}

export interface PredictionPage {
  items: Prediction[];
  total: number;
}

export interface ModelVersion {
  id: string;
  name: string;
  algorithm: string;
  feature_set: string;
  is_active: boolean;
  created_at: string;
}

export type FeatureName = "Ia" | "Ib" | "Ic" | "Va" | "Vb" | "Vc";
export type MeasurementKey = Lowercase<FeatureName>;
export type Measurements = Record<MeasurementKey, number>;

export interface ModelInfo {
  name: string;
  feature_set: string;
  metric: string;
}

export interface Fault {
  label: string;
  code: string;
  bits: Record<"G" | "C" | "B" | "A", number>;
  ground_involved: boolean;
  phases: string[];
}

export interface Warning {
  code: string;
  message: string;
}

export type InputStatus = "in_distribution" | "out_of_distribution";

export interface PredictionResult {
  prediction: Fault;
  input: Measurements;
  input_assessment: {
    status: InputStatus;
    ranges: { feature: FeatureName; value: number; min: number; max: number; within: boolean }[];
    standardized_outliers: { feature: string; z: number }[];
    nearest_distance: number;
    distance_threshold: number;
    distance_exceeded: boolean;
  };
  voting: {
    k: number;
    weights: string;
    distribution: { label: string; count: number; share: number }[];
  };
  neighbors: {
    rank: number;
    label: string;
    distance: number;
    used_in_vote: boolean;
    synthetic: boolean;
    values: Measurements;
  }[];
  warnings: Warning[];
  explanation: string[];
  model: ModelInfo;
  saved: boolean;
  id: string | null;
}

export interface BatchValidation {
  delimiter: string;
  columns: string[];
  ignored_columns: string[];
  total_rows: number;
  valid_rows: number;
  invalid_rows: number;
  preview: { row: number; values: Record<MeasurementKey, string>; error: string | null }[];
  errors: { row: number; error: string }[];
}

export interface BatchRow {
  row: number;
  input: Measurements | null;
  prediction: Fault | null;
  input_status: InputStatus | null;
  nearest_distance: number | null;
  warnings: Warning[];
  explanation: string[];
  error: string | null;
}

export interface BatchResult {
  filename: string;
  ignored_columns: string[];
  summary: {
    total_rows: number;
    succeeded_rows: number;
    failed_rows: number;
    in_distribution: number;
    out_of_distribution: number;
    rows_with_warnings: number;
    distribution: { label: string; count: number }[];
  };
  rows: BatchRow[];
  model: ModelInfo;
  saved: boolean;
  id: string | null;
}

export interface BatchRecord {
  id: string;
  filename: string;
  total_rows: number;
  succeeded_rows: number;
  failed_rows: number;
  created_at: string;
}

export interface BatchPage {
  items: BatchRecord[];
  total: number;
}
