import { useState } from "react";
import { Link } from "react-router";
import { useAuth } from "../hooks/useAuth";
import { Button } from "./ui/Button";

export function AccountMenu() {
  const { status, user, logout } = useAuth();
  const [failed, setFailed] = useState(false);

  if (status === "guest") {
    return (
      <div className="flex gap-3 text-sm">
        <Link to="/login" className="font-medium text-sky-700">
          Masuk
        </Link>
        <Link to="/register" className="font-medium text-sky-700">
          Daftar
        </Link>
      </div>
    );
  }
  if (!user) return null;

  return (
    <div className="flex flex-wrap items-center gap-3 text-sm">
      <span className="text-slate-600">{user.email}</span>
      {failed && <span role="alert" className="text-rose-700">Gagal keluar, coba lagi.</span>}
      <Button
        onClick={() => {
          setFailed(false);
          logout().catch(() => setFailed(true));
        }}
      >
        Keluar
      </Button>
    </div>
  );
}
