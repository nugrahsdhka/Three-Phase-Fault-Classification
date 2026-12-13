import type { ReactNode } from "react";
import { useAsync } from "../hooks/useAsync";
import { getLiveness, getReadiness } from "../services/healthService";
import { ApiStatusContext, type ApiStatus } from "./apiStatusContext";

async function loadStatus(signal: AbortSignal): Promise<ApiStatus> {
  const [liveness, readiness] = await Promise.all([getLiveness(signal), getReadiness(signal)]);
  return { liveness, readiness, checkedAt: new Date() };
}

export function ApiStatusProvider({ children }: { children: ReactNode }) {
  const status = useAsync(loadStatus);
  return <ApiStatusContext value={status}>{children}</ApiStatusContext>;
}
