import { createContext } from "react";
import type { AsyncState } from "../hooks/useAsync";
import type { Liveness, Readiness } from "../types/api";

export interface ApiStatus {
  liveness: Liveness;
  readiness: Readiness;
  checkedAt: Date;
}

export const ApiStatusContext = createContext<AsyncState<ApiStatus> | null>(null);
