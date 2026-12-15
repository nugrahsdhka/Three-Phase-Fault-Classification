import { Alert } from "../components/ui/Alert";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { useApiStatus } from "../hooks/useApiStatus";

export function SystemStatusPage() {
  const { data, error, loading, reload } = useApiStatus();

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Status sistem</h1>
        <p className="mt-1 text-sm text-slate-600">
          Deteksi gangguan satu sampel dan batch CSV sudah tersedia. Pengguna login mendapat riwayat otomatis.
        </p>
      </div>

      {error && <Alert>{error.message}</Alert>}

      {data && (
        <div className="grid gap-4 sm:grid-cols-2">
          <Card title="API">
            <Badge tone="success">Berjalan</Badge>
            <p className="mt-2 text-sm text-slate-600">Versi {data.liveness.version}</p>
          </Card>
          <Card title="Database">
            {data.readiness.database === "ok" ? (
              <Badge tone="success">Terhubung</Badge>
            ) : (
              <Badge tone="danger">Tidak terhubung</Badge>
            )}
          </Card>
        </div>
      )}

      <div className="flex items-center gap-3">
        <Button onClick={reload} disabled={loading}>
          {loading ? "Memeriksa…" : "Periksa ulang"}
        </Button>
        {data && (
          <span className="text-xs text-slate-500">
            Diperiksa {data.checkedAt.toLocaleTimeString("id-ID")}
          </span>
        )}
      </div>
    </div>
  );
}
