import { Card } from "../components/ui/Card";
import { useAuth } from "../hooks/useAuth";

export function FaultDetectionPage() {
  const { user } = useAuth();
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Deteksi gangguan</h1>
      <Card title="Belum tersedia">
        <p className="text-sm text-slate-600">
          Model klasifikasi belum diintegrasikan, jadi belum ada prediksi yang bisa dijalankan.
          Halaman ini dapat diakses tanpa login.
        </p>
        <p className="mt-2 text-sm text-slate-600">
          {user ? `Anda masuk sebagai ${user.email}.` : "Anda sedang mengakses sebagai tamu."}
        </p>
      </Card>
    </div>
  );
}
