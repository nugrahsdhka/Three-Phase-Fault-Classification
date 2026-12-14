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
