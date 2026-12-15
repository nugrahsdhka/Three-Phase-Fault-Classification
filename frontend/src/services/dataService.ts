import type {
  Measurements,
  ModelVersion,
  PredictionPage,
  PredictionResult,
} from "../types/api";
import { apiRequest } from "./apiClient";

export const getPredictions = (signal?: AbortSignal) =>
  apiRequest<PredictionPage>("/predictions", { signal });

export const getModelVersions = (signal?: AbortSignal) =>
  apiRequest<ModelVersion[]>("/models", { signal });

export const createPrediction = (input: Measurements) =>
  apiRequest<PredictionResult>("/predictions", { method: "POST", body: JSON.stringify(input) });
