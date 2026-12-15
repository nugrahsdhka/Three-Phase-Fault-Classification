import { useRef, useState, type ChangeEvent } from "react";
import { useAuth } from "../../hooks/useAuth";
import { createBatch, validateBatch } from "../../services/dataService";
import type { BatchResult, BatchValidation } from "../../types/api";
import { Alert } from "../ui/Alert";
import { Button } from "../ui/Button";
import { BatchPreview } from "./BatchPreview";
import { BatchResultView } from "./BatchResultView";

// Sama dengan batas backend (app/services/csv_input.py).
const MAX_BYTES = 2 * 1024 * 1024;

export function BatchPanel() {
  const { user, status } = useAuth();
  const owner = user?.id ?? null;
  const [file, setFile] = useState<File | null>(null);
  const [check, setCheck] = useState<BatchValidation | null>(null);
  const [shown, setShown] = useState<{ result: BatchResult; owner: string | null } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [step, setStep] = useState<"checking" | "processing" | null>(null);
  const revision = useRef(0);
  const result = shown && shown.owner === owner ? shown.result : null;

  async function choose(event: ChangeEvent<HTMLInputElement>) {
    const picked = event.target.files?.[0] ?? null;
    const mine = ++revision.current;
    setFile(picked);
    setCheck(null);
    setShown(null);
    setError(null);
    setStep(null);
    if (!picked) return;
    if (picked.size > MAX_BYTES) {
      setError("Ukuran file melebihi 2 MB.");
      return;
    }
    setStep("checking");
    try {
      const response = await validateBatch(picked);
      if (mine === revision.current) setCheck(response);
    } catch (e) {
      if (mine === revision.current) setError((e as Error).message);
    } finally {
      if (mine === revision.current) setStep(null);
    }
  }

  async function process() {
    if (!file) return;
    const mine = revision.current;
    setShown(null);
    setError(null);
    setStep("processing");
    try {
      const response = await createBatch(file);
      if (mine === revision.current) setShown({ result: response, owner });
    } catch (e) {
      if (mine === revision.current) setError((e as Error).message);
    } finally {
      if (mine === revision.current) setStep(null);
    }
  }

  return (
    <div className="space-y-4">
      <div>
        <label htmlFor="batch-file" className="mb-1 block text-sm font-medium">
          File CSV
        </label>
        <input
          id="batch-file"
          type="file"
          accept=".csv,text/csv"
          disabled={status === "loading"}
          onChange={choose}
          className="block w-full text-sm file:mr-3 file:rounded-md file:border file:border-slate-300 file:bg-white file:px-3 file:py-2"
        />
        <p className="mt-1 text-xs text-slate-500">
          Wajib ada kolom Ia, Ib, Ic, Va, Vb, Vc; kolom lain diabaikan, jadi format dataset asli
          bisa langsung dipakai. Maksimal 2 MB dan 10.000 baris.
        </p>
      </div>

      {step && (
        <div role="status" className="text-sm">
          <p>
            {step === "checking"
              ? "Langkah 1 dari 2: memeriksa file…"
              : `Langkah 2 dari 2: memprediksi ${check?.valid_rows ?? ""} baris…`}
          </p>
          <progress aria-label="Progres batch" className="w-full" />
        </div>
      )}
      {error && <Alert>{error}</Alert>}

      {check && !result && <BatchPreview check={check} />}
      {check && !result && (
        <Button onClick={process} disabled={step !== null || check.valid_rows === 0}>
          Proses {check.valid_rows} baris valid
        </Button>
      )}
      <div aria-live="polite">{result && <BatchResultView result={result} />}</div>
    </div>
  );
}
