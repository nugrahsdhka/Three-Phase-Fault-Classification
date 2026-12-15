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

export interface PredictionResult {
  prediction: {
    label: string;
    code: string;
    bits: Record<"G" | "C" | "B" | "A", number>;
    ground_involved: boolean;
    phases: string[];
  };
  input: Measurements;
  input_assessment: {
    status: "in_distribution" | "out_of_distribution";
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
  warnings: { code: string; message: string }[];
  model: { name: string; feature_set: string; metric: string };
  saved: boolean;
}
