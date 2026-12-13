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
