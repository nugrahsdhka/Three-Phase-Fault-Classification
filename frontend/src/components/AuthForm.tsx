import { useState, type FormEvent } from "react";
import { Link, Navigate, useLocation } from "react-router";
import { useAuth } from "../hooks/useAuth";
import { ApiError } from "../services/apiClient";
import { Alert } from "./ui/Alert";
import { Button } from "./ui/Button";
import { TextField } from "./ui/TextField";

const PASSWORD_MIN = 10;

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const auth = useAuth();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const isRegister = mode === "register";
  // `from` hanya berasal dari state router internal, bukan dari URL, jadi bukan open redirect.
  const from = (location.state as { from?: string } | null)?.from ?? "/";
  if (auth.user) return <Navigate to={from} replace />;

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (isRegister && password !== confirmation) {
      setError("Konfirmasi password tidak sama.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await (isRegister ? auth.register : auth.login)(email, password);
    } catch (e) {
      const invalid = e instanceof ApiError && e.code === "validation_error";
      setError(
        invalid ? "Periksa kembali email dan password." : (e as Error).message,
      );
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-sm">
      <h1 className="mb-6 text-2xl font-semibold">{isRegister ? "Daftar" : "Masuk"}</h1>
      <form onSubmit={submit} className="space-y-4">
        {error && <Alert>{error}</Alert>}
        <TextField
          label="Email"
          type="email"
          autoComplete="email"
          required
          maxLength={254}
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
        <TextField
          label="Password"
          type="password"
          autoComplete={isRegister ? "new-password" : "current-password"}
          required
          minLength={isRegister ? PASSWORD_MIN : undefined}
          maxLength={128}
          hint={isRegister ? `Minimal ${PASSWORD_MIN} karakter.` : undefined}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
        {isRegister && (
          <TextField
            label="Ulangi password"
            type="password"
            autoComplete="new-password"
            required
            value={confirmation}
            onChange={(e) => setConfirmation(e.target.value)}
          />
        )}
        <Button type="submit" disabled={busy} className="w-full">
          {busy ? "Memproses…" : isRegister ? "Buat akun" : "Masuk"}
        </Button>
      </form>
      <p className="mt-4 text-sm text-slate-600">
        {isRegister ? "Sudah punya akun? " : "Belum punya akun? "}
        <Link
          to={isRegister ? "/login" : "/register"}
          state={location.state}
          className="text-sky-700 underline"
        >
          {isRegister ? "Masuk" : "Daftar"}
        </Link>
      </p>
    </div>
  );
}
