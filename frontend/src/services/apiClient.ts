import type { ApiErrorBody } from "../types/api";

const BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api/v1";
const TIMEOUT_MS = 8000;

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly requestId?: string,
    readonly body?: unknown,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

function isErrorBody(value: unknown): value is ApiErrorBody {
  return typeof value === "object" && value !== null && "error" in value;
}

// Token CSRF hanya disimpan di memori; diperoleh lagi dari /auth/me setelah reload.
let csrfToken: string | null = null;
export const setCsrfToken = (token: string | null) => {
  csrfToken = token;
};

/** Dipanggil saat server menyatakan sesi tidak sah, agar UI ikut menyesuaikan. */
let sessionErrorHandler: ((code: string) => void) | null = null;
export const onSessionError = (handler: ((code: string) => void) | null) => {
  sessionErrorHandler = handler;
};

export async function apiRequest<T>(
  path: string,
  init: RequestInit = {},
  timeoutMs = TIMEOUT_MS,
): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
  if (init.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  if (csrfToken && init.method && init.method !== "GET") headers.set("X-CSRF-Token", csrfToken);

  const timeout = AbortSignal.timeout(timeoutMs);
  let response: Response;
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      ...init,
      headers,
      // Cookie sesi bersifat HttpOnly; browser yang mengirimnya.
      credentials: "include",
      signal: init.signal ? AbortSignal.any([init.signal, timeout]) : timeout,
    });
  } catch (error) {
    if (init.signal?.aborted) throw error;
    throw new ApiError(0, "network_error", "API tidak dapat dihubungi.");
  }

  if (response.status === 204) return undefined as T;
  const body: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    if (isErrorBody(body)) {
      const { code, message, request_id } = body.error;
      // Token sesi yang sudah mati tidak boleh ikut di request berikutnya sebagai guest.
      if (code === "not_authenticated") setCsrfToken(null);
      if (code === "not_authenticated" || code === "csrf_failed") sessionErrorHandler?.(code);
      throw new ApiError(response.status, code, message, request_id, body);
    }
    throw new ApiError(response.status, "http_error", `HTTP ${response.status}`, undefined, body);
  }
  if (body === null) {
    throw new ApiError(response.status, "invalid_response", "Respons API bukan JSON.");
  }
  return body as T;
}
