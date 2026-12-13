import { useApiStatus } from "../hooks/useApiStatus";
import { Badge } from "./ui/Badge";

export function ApiStatusBadge() {
  const { data, loading } = useApiStatus();
  if (loading) return <Badge tone="neutral">Memeriksa…</Badge>;
  if (data?.readiness.status === "ok") return <Badge tone="success">Sistem siap</Badge>;
  return <Badge tone="danger">Sistem belum siap</Badge>;
}
