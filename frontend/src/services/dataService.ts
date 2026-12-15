import type {
  BatchPage,
  BatchResult,
  BatchValidation,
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

export const getBatches = (signal?: AbortSignal) =>
  apiRequest<BatchPage>("/predictions/batches", { signal });

// File dikirim apa adanya; batas waktunya lebih longgar daripada request biasa.
const sendCsv = <T>(path: string, file: File) =>
  apiRequest<T>(
    path,
    { method: "POST", body: file, headers: { "Content-Type": "text/csv" } },
    120_000,
  );

export const validateBatch = (file: File) =>
  sendCsv<BatchValidation>("/predictions/batch/validate", file);

export const createBatch = (file: File) =>
  sendCsv<BatchResult>(`/predictions/batch?filename=${encodeURIComponent(file.name)}`, file);
