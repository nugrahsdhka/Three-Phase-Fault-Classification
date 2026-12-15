import { useState } from "react";
import type { BatchResult, BatchRow } from "../../types/api";
import { downloadCsv } from "../../utilities/csv";
import { batchCsv } from "../../utilities/exportResults";
import { formatNumber } from "../../utilities/measurement";
import { FaultSummary } from "../prediction/FaultSummary";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";
import { Card } from "../ui/Card";
import { Cell, Table } from "../ui/Table";
import { DistributionChart } from "./DistributionChart";

const PAGE_SIZE = 25;

const statusText = (row: BatchRow) =>
  row.input_status === "in_distribution" ? "dalam sebaran" : "di luar sebaran";

export function BatchResultView({ result }: { result: BatchResult }) {
  const [page, setPage] = useState(0);
  const [selected, setSelected] = useState<BatchRow | null>(null);
  const { summary, rows } = result;
  const pages = Math.ceil(rows.length / PAGE_SIZE);
  const exportName = `${result.filename.replace(/\.csv$/i, "")}_hasil.csv`;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <Badge tone={result.saved ? "success" : "neutral"}>
          {result.saved ? "Tersimpan di riwayat" : "Tidak disimpan"}
        </Badge>
        <Button onClick={() => downloadCsv(exportName, batchCsv(result))}>Ekspor CSV</Button>
      </div>

      <Card title="Ringkasan">
        <dl className="grid grid-cols-2 gap-3 text-sm sm:grid-cols-3">
          {[
            ["Total baris", summary.total_rows],
            ["Berhasil diprediksi", summary.succeeded_rows],
            ["Gagal validasi", summary.failed_rows],
            ["Dalam sebaran data latih", summary.in_distribution],
            ["Di luar sebaran", summary.out_of_distribution],
            ["Dengan peringatan", summary.rows_with_warnings],
          ].map(([name, value]) => (
            <div key={name}>
              <dt className="text-slate-500">{name}</dt>
              <dd className="text-xl font-semibold">{value}</dd>
            </div>
          ))}
        </dl>
      </Card>

      <Card title="Distribusi kelas hasil klasifikasi">
        <DistributionChart data={summary.distribution} />
        <p className="mt-2 text-xs text-slate-500">
          Hitungan keluaran model pada file ini, bukan catatan gangguan yang terjadi.
        </p>
      </Card>

      <Card title="Hasil per baris">
        <Table
          label="Hasil per baris"
          head={["Baris", "Kelas", "Input", "Jarak", "Peringatan", ""]}
        >
          {rows.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE).map((row) => (
            <tr key={row.row}>
              <Cell>{row.row}</Cell>
              {row.prediction ? (
                <>
                  <Cell>{row.prediction.label}</Cell>
                  <Cell>{statusText(row)}</Cell>
                  <Cell>{formatNumber(row.nearest_distance!)}</Cell>
                  <Cell>{row.warnings.length}</Cell>
                  <Cell>
                    <button
                      type="button"
                      className="text-sky-700 underline"
                      aria-label={`Detail baris ${row.row}`}
                      onClick={() => setSelected(row)}
                    >
                      Detail
                    </button>
                  </Cell>
                </>
              ) : (
                <td colSpan={5} className="py-1.5 text-rose-800">
                  {row.error}
                </td>
              )}
            </tr>
          ))}
        </Table>
        {pages > 1 && (
          <div className="mt-3 flex items-center gap-3 text-sm">
            <Button disabled={page === 0} onClick={() => setPage(page - 1)}>
              Sebelumnya
            </Button>
            <span>
              Halaman {page + 1} dari {pages}
            </span>
            <Button disabled={page >= pages - 1} onClick={() => setPage(page + 1)}>
              Berikutnya
            </Button>
          </div>
        )}
      </Card>

      {selected?.prediction && (
        <Card title={`Detail baris ${selected.row}`}>
          <FaultSummary fault={selected.prediction} />
          <ul className="mt-3 space-y-1 text-sm">
            {selected.explanation.map((sentence) => (
              <li key={sentence}>{sentence}</li>
            ))}
          </ul>
          {selected.warnings.length > 0 && (
            <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-amber-900">
              {selected.warnings.map((w) => (
                <li key={w.code}>{w.message}</li>
              ))}
            </ul>
          )}
          <p className="mt-3 text-xs text-slate-500">
            Voting dan daftar tetangga tersedia di tab Satu sampel.
          </p>
        </Card>
      )}
    </div>
  );
}
