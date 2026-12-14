import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { onSessionError } from "../services/apiClient";
import * as authService from "../services/authService";
import type { User } from "../types/api";
import { AuthContext, type AuthState } from "./authContext";

type Snapshot = Pick<AuthState, "status" | "user">;

const fromUser = (user: User | null): Snapshot =>
  user ? { status: "authenticated", user } : { status: "guest", user: null };

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<Snapshot>({ status: "loading", user: null });
  // Jawaban /auth/me yang terlambat tidak boleh menimpa hasil login/logout yang lebih baru.
  const version = useRef(0);

  const refresh = useCallback(async () => {
    const mine = ++version.current;
    try {
      const user = await authService.fetchCurrentUser();
      if (mine === version.current) setState(fromUser(user));
    } catch {
      if (mine === version.current) {
        // Gangguan sesaat tidak mengubah status yang sudah diketahui.
        setState((s) => (s.status === "loading" ? { status: "error", user: null } : s));
      }
    }
  }, []);

  useEffect(() => {
    onSessionError((code) => {
      if (code === "csrf_failed") void refresh();
      else {
        version.current++;
        setState(fromUser(null));
      }
    });
    void refresh();
    // Tab lain mungkin sudah login/logout, sehingga sesi di cookie berubah.
    const onFocus = () => void refresh();
    window.addEventListener("focus", onFocus);
    return () => {
      window.removeEventListener("focus", onFocus);
      onSessionError(null);
    };
  }, [refresh]);

  const actions = useMemo(() => {
    const apply = async (action: Promise<User | null>) => {
      const user = await action;
      version.current++;
      setState(fromUser(user));
    };
    return {
      login: (email: string, password: string) => apply(authService.login(email, password)),
      register: (email: string, password: string) => apply(authService.register(email, password)),
      logout: () => apply(authService.logout().then(() => null)),
    };
  }, []);

  const value = useMemo(() => ({ ...state, ...actions, refresh }), [state, actions, refresh]);
  return <AuthContext value={value}>{children}</AuthContext>;
}
