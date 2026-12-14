import { Alert } from "../components/ui/Alert";
import { useAsync } from "../hooks/useAsync";
import { getPredictions } from "../services/dataService";

export function HistoryPage() {
  const { data, error, loading } = useAsync(getPredictions);
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Riwayat prediksi</h1>
      {loading && <p className="text-sm text-slate-500">Memuat…</p>}
      {error && <Alert>{error.message}</Alert>}
      {data?.total === 0 && <p className="text-sm text-slate-600">Belum ada riwayat prediksi.</p>}
      {data && data.total > 0 && (
        <>
          <p className="text-sm text-slate-600">
            Menampilkan {data.items.length} dari {data.total} prediksi.
          </p>
          <ul className="divide-y divide-slate-200 rounded-lg border border-slate-200 bg-white">
            {data.items.map((item) => (
              <li key={item.id} className="flex justify-between gap-4 px-4 py-3 text-sm">
                <span className="font-medium">{item.label}</span>
                <span className="text-slate-500">
                  {new Date(item.created_at).toLocaleString("id-ID")}
                </span>
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}
