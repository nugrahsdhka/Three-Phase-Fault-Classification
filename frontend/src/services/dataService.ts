import type { ModelVersion, PredictionPage } from "../types/api";
import { apiRequest } from "./apiClient";

export const getPredictions = (signal?: AbortSignal) =>
  apiRequest<PredictionPage>("/predictions", { signal });

export const getModelVersions = (signal?: AbortSignal) =>
  apiRequest<ModelVersion[]>("/models", { signal });
