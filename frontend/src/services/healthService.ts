import type { Liveness, Readiness } from "../types/api";
import { ApiError, apiRequest } from "./apiClient";

export const getLiveness = (signal?: AbortSignal) => apiRequest<Liveness>("/health", { signal });

export async function getReadiness(signal?: AbortSignal): Promise<Readiness> {
  try {
    return await apiRequest<Readiness>("/health/ready", { signal });
  } catch (error) {
    // 503 adalah jawaban sah "belum siap", bukan kegagalan komunikasi.
    const body = error instanceof ApiError ? (error.body as Partial<Readiness> | null) : null;
    if (error instanceof ApiError && error.status === 503 && body?.database) {
      return body as Readiness;
    }
    throw error;
  }
}
