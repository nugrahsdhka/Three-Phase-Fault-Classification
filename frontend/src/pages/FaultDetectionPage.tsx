import { useRef, useState } from "react";
import { PredictionForm } from "../components/prediction/PredictionForm";
import { PredictionResultView } from "../components/prediction/PredictionResultView";
import { Alert } from "../components/ui/Alert";
import { useAuth } from "../hooks/useAuth";
import { createPrediction } from "../services/dataService";
import type { Measurements, PredictionResult } from "../types/api";

export function FaultDetectionPage() {
  const { user, status } = useAuth();
  const [result, setResult] = useState<PredictionResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  // Hasil hanya ditampilkan bila masih cocok dengan isian form.
  const revision = useRef(0);

  function reset() {
    revision.current++;
    setResult(null);
    setError(null);
  }

  async function submit(input: Measurements) {
    reset();
    const mine = revision.current;
    setBusy(true);
    try {
      const response = await createPrediction(input);
      if (mine === revision.current) setResult(response);
    } catch (e) {
      if (mine === revision.current) setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Deteksi gangguan</h1>
        <p className="mt-1 text-sm text-slate-600">
          Masukkan arus dan tegangan tiga fasa dengan skala yang sama seperti dataset latih. Koma
          atau titik desimal diterima.
        </p>
        <p className="mt-1 text-sm text-slate-600">
          {user
            ? `Anda masuk sebagai ${user.email}. Hasil belum disimpan ke riwayat.`
            : "Anda sedang mengakses sebagai tamu. Hasil tidak disimpan."}
        </p>
      </div>
      {/* Menunggu status sesi agar token CSRF sudah ada sebelum mengirim. */}
      <PredictionForm
        disabled={busy || status === "loading"}
        busy={busy}
        onSubmit={submit}
        onChange={reset}
      />
      {error && <Alert>{error}</Alert>}
      <div aria-live="polite">{result && <PredictionResultView result={result} />}</div>
    </div>
  );
}
