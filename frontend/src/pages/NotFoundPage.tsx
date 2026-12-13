import { Link } from "react-router";

export function NotFoundPage() {
  return (
    <div>
      <h1 className="text-2xl font-semibold">Halaman tidak ditemukan</h1>
      <Link to="/" className="mt-3 inline-block text-sm text-sky-700 underline">
        Kembali ke status sistem
      </Link>
    </div>
  );
}
