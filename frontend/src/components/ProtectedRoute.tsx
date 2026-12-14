import { Navigate, Outlet, useLocation } from "react-router";
import { useAuth } from "../hooks/useAuth";
import type { User } from "../types/api";
import { Alert } from "./ui/Alert";
import { Button } from "./ui/Button";

/** Hanya kenyamanan UI. Penegakan akses yang sebenarnya ada di backend. */
export function ProtectedRoute({ role }: { role?: User["role"] }) {
  const { status, user, refresh } = useAuth();
  const location = useLocation();

  if (status === "loading") return <p className="text-sm text-slate-500">Memeriksa sesi…</p>;
  if (status === "error") {
    return (
      <div className="space-y-3">
        <Alert>Status login tidak bisa diperiksa. API tidak dapat dihubungi.</Alert>
        <Button onClick={() => void refresh()}>Coba lagi</Button>
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  if (role && user.role !== role) {
    return <Alert>Anda tidak memiliki akses ke halaman ini.</Alert>;
  }
  return <Outlet />;
}
