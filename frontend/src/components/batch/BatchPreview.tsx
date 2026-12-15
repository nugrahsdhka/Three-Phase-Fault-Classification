import type { BatchValidation, MeasurementKey } from "../../types/api";
import { Card } from "../ui/Card";
import { Cell, Table } from "../ui/Table";

const FIELDS: MeasurementKey[] = ["ia", "ib", "ic", "va", "vb", "vc"];
const MAX_ERRORS = 50;

export function BatchPreview({ check }: { check: BatchValidation }) {
  return (
    <div className="space-y-4">
      <Card title="Pratinjau file">
        <p className="mb-2 text-sm">
          {check.total_rows} baris data: <strong>{check.valid_rows} valid</strong>,{" "}
          {check.invalid_rows} bermasalah.
          {check.ignored_columns.length > 0 &&
            ` Kolom diabaikan: ${check.ignored_columns.join(", ")}.`}
        </p>
        <Table label="Pratinjau" head={["Baris", "Ia", "Ib", "Ic", "Va", "Vb", "Vc", "Status"]}>
          {check.preview.map((row) => (
            <tr key={row.row}>
              <Cell>{row.row}</Cell>
              {FIELDS.map((field) => (
                <Cell key={field}>{row.values[field]}</Cell>
              ))}
              <Cell>{row.error ?? "valid"}</Cell>
            </tr>
          ))}
        </Table>
        {check.total_rows > check.preview.length && (
          <p className="mt-2 text-xs text-slate-500">
            Menampilkan {check.preview.length} baris pertama.
          </p>
        )}
      </Card>
      {check.invalid_rows > 0 && (
        <Card title="Baris bermasalah (tidak diprediksi)">
          <ul aria-label="Baris bermasalah" className="space-y-1 text-sm text-rose-800">
            {check.errors.slice(0, MAX_ERRORS).map((e) => (
              <li key={e.row}>
                Baris {e.row}: {e.error}
              </li>
            ))}
          </ul>
          {check.errors.length > MAX_ERRORS && (
            <p className="mt-2 text-xs text-slate-500">
              {check.errors.length - MAX_ERRORS} lainnya tercantum di ekspor hasil.
            </p>
          )}
        </Card>
      )}
    </div>
  );
}
