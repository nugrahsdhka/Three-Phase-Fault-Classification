import type { ReactNode } from "react";
import { Alert } from "../components/ui/Alert";
import { useAsync } from "../hooks/useAsync";
import { getBatches, getPredictions } from "../services/dataService";

function List({
  title,
  empty,
  state,
}: {
  title: string;
  empty: string;
  state: {
    data: { total: number; rows: { id: string; main: ReactNode; at: string }[] } | null;
    error: Error | null;
    loading: boolean;
  };
}) {
  const { data, error, loading } = state;
  return (
    <section className="space-y-2">
      <h2 className="text-lg font-semibold">{title}</h2>
      {loading && <p className="text-sm text-slate-500">Memuat…</p>}
      {error && <Alert>{error.message}</Alert>}
      {data?.total === 0 && <p className="text-sm text-slate-600">{empty}</p>}
      {data && data.total > 0 && (
        <>
          <p className="text-sm text-slate-600">
            Menampilkan {data.rows.length} dari {data.total}.
          </p>
          <ul
            aria-label={title}
            className="divide-y divide-slate-200 rounded-lg border border-slate-200 bg-white"
          >
            {data.rows.map((row) => (
              <li key={row.id} className="flex justify-between gap-4 px-4 py-3 text-sm">
                <span className="font-medium break-all">{row.main}</span>
                <span className="shrink-0 text-slate-500">
                  {new Date(row.at).toLocaleString("id-ID")}
                </span>
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

export function HistoryPage() {
  const single = useAsync(getPredictions);
  const batch = useAsync(getBatches);
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Riwayat prediksi</h1>
      <List
        title="Satu sampel"
        empty="Belum ada riwayat prediksi."
        state={{
          ...single,
          data: single.data && {
            total: single.data.total,
            rows: single.data.items.map((i) => ({ id: i.id, main: i.label, at: i.created_at })),
          },
        }}
      />
      <List
        title="Batch"
        empty="Belum ada riwayat batch."
        state={{
          ...batch,
          data: batch.data && {
            total: batch.data.total,
            rows: batch.data.items.map((i) => ({
              id: i.id,
              main: `${i.filename} — ${i.succeeded_rows} berhasil, ${i.failed_rows} gagal`,
              at: i.created_at,
            })),
          },
        }}
      />
    </div>
  );
}
