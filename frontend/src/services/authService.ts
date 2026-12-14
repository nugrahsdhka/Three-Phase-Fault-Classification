import type { SessionResponse, User } from "../types/api";
import { ApiError, apiRequest, setCsrfToken } from "./apiClient";

async function startSession(path: string, email: string, password: string): Promise<User> {
  const session = await apiRequest<SessionResponse>(path, {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  setCsrfToken(session.csrf_token);
  return session.user;
}

export const login = (email: string, password: string) =>
  startSession("/auth/login", email, password);

export const register = (email: string, password: string) =>
  startSession("/auth/register", email, password);

/** null berarti guest. */
export async function fetchCurrentUser(): Promise<User | null> {
  try {
    const session = await apiRequest<SessionResponse>("/auth/me");
    setCsrfToken(session.csrf_token);
    return session.user;
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      setCsrfToken(null);
      return null;
    }
    throw error;
  }
}

export async function logout(): Promise<void> {
  try {
    await apiRequest<void>("/auth/logout", { method: "POST" });
  } catch (error) {
    // 401: sesi memang sudah berakhir. Error lain berarti sesi mungkin masih hidup.
    if (!(error instanceof ApiError && error.status === 401)) throw error;
  }
  setCsrfToken(null);
}
