import { useState } from "react";
import { BatchPanel } from "../components/batch/BatchPanel";
import { SinglePanel } from "../components/prediction/SinglePanel";
import { useAuth } from "../hooks/useAuth";
import { cn } from "../utilities/cn";

const TABS = [
  { id: "single", label: "Satu sampel" },
  { id: "batch", label: "Batch CSV" },
] as const;

export function FaultDetectionPage() {
  const { user } = useAuth();
  const [tab, setTab] = useState<(typeof TABS)[number]["id"]>("single");

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Deteksi gangguan</h1>
        <p className="mt-1 text-sm text-slate-600">
          Klasifikasi dari arus dan tegangan tiga fasa dengan skala yang sama seperti dataset
          latih. Koma atau titik desimal diterima.
        </p>
        <p className="mt-1 text-sm text-slate-600">
          {user
            ? `Anda masuk sebagai ${user.email}. Hasil otomatis disimpan ke riwayat.`
            : "Anda sedang mengakses sebagai tamu. Hasil tidak disimpan; ekspor bila perlu."}
        </p>
      </div>
      <div role="tablist" aria-label="Jenis prediksi" className="flex gap-2">
        {TABS.map(({ id, label }) => (
          <button
            key={id}
            type="button"
            role="tab"
            id={`tab-${id}`}
            aria-selected={tab === id}
            aria-controls={`panel-${id}`}
            onClick={() => setTab(id)}
            className={cn(
              "rounded-md border px-3 py-1.5 text-sm",
              tab === id ? "border-slate-900 bg-white font-medium" : "border-slate-300",
            )}
          >
            {label}
          </button>
        ))}
      </div>
      {/* Keduanya tetap terpasang agar isian tidak hilang saat berpindah tab. */}
      <div role="tabpanel" id="panel-single" aria-labelledby="tab-single" hidden={tab !== "single"}>
        <SinglePanel />
      </div>
      <div role="tabpanel" id="panel-batch" aria-labelledby="tab-batch" hidden={tab !== "batch"}>
        <BatchPanel />
      </div>
    </div>
  );
}
