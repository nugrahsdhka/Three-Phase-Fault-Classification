import { Alert } from "../components/ui/Alert";
import { Badge } from "../components/ui/Badge";
import { useAsync } from "../hooks/useAsync";
import { getModelVersions } from "../services/dataService";

export function ModelManagementPage() {
  const { data, error, loading } = useAsync(getModelVersions);
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Model Management</h1>
      <p className="text-sm text-slate-600">Training dan aktivasi model belum tersedia.</p>
      {loading && <p className="text-sm text-slate-500">Memuat…</p>}
      {error && <Alert>{error.message}</Alert>}
      {data?.length === 0 && <p className="text-sm text-slate-600">Belum ada versi model.</p>}
      {data && data.length > 0 && (
        <ul className="divide-y divide-slate-200 rounded-lg border border-slate-200 bg-white">
          {data.map((model) => (
            <li key={model.id} className="flex justify-between gap-4 px-4 py-3 text-sm">
              <span>
                {model.name} · {model.algorithm} · {model.feature_set}
              </span>
              {model.is_active && <Badge tone="success">Aktif</Badge>}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
