import { useRef, useState } from "react";
import { useAuth } from "../../hooks/useAuth";
import { createPrediction } from "../../services/dataService";
import type { Measurements, PredictionResult } from "../../types/api";
import { Alert } from "../ui/Alert";
import { PredictionForm } from "./PredictionForm";
import { PredictionResultView } from "./PredictionResultView";

export function SinglePanel() {
  const { user, status } = useAuth();
  const [shown, setShown] = useState<{ result: PredictionResult; owner: string | null } | null>(
    null,
  );
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  // Hasil hanya ditampilkan bila masih cocok dengan isian form dan pemiliknya.
  const revision = useRef(0);
  const owner = user?.id ?? null;

  function reset() {
    revision.current++;
    setShown(null);
    setError(null);
  }

  async function submit(input: Measurements) {
    reset();
    const mine = revision.current;
    setBusy(true);
    try {
      const result = await createPrediction(input);
      if (mine === revision.current) setShown({ result, owner });
    } catch (e) {
      if (mine === revision.current) setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-4">
      {/* Menunggu status sesi agar token CSRF sudah ada sebelum mengirim. */}
      <PredictionForm
        disabled={busy || status === "loading"}
        busy={busy}
        onSubmit={submit}
        onChange={reset}
      />
      {busy && <progress aria-label="Memproses prediksi" className="w-full" />}
      {error && <Alert>{error}</Alert>}
      <div aria-live="polite">
        {shown && shown.owner === owner && <PredictionResultView result={shown.result} />}
      </div>
    </div>
  );
}
