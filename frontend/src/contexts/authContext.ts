import { createContext } from "react";
import type { User } from "../types/api";

export interface AuthState {
  /** "error": status login tidak bisa dipastikan (API tidak terjangkau). */
  status: "loading" | "guest" | "authenticated" | "error";
  user: User | null;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refresh: () => Promise<void>;
}

export const AuthContext = createContext<AuthState | null>(null);
