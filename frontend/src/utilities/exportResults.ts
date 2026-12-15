import type { BatchResult, Fault, PredictionResult, Warning } from "../types/api";
import { toCsv, type CsvCell } from "./csv";

const HEADER = [
  "baris", "Ia", "Ib", "Ic", "Va", "Vb", "Vc", "kelas", "G", "C", "B", "A",
  "status_input", "jarak_terdekat", "peringatan", "error", "model",
];

interface Line {
  row: number;
  input: PredictionResult["input"] | null;
  prediction: Fault | null;
  status: string | null;
  distance: number | null;
  warnings: Warning[];
  error: string | null;
}

function cells(line: Line, model: string): CsvCell[] {
  const { input, prediction } = line;
  return [
    line.row,
    input?.ia, input?.ib, input?.ic, input?.va, input?.vb, input?.vc,
    prediction?.label,
    prediction?.bits.G, prediction?.bits.C, prediction?.bits.B, prediction?.bits.A,
    line.status,
    line.distance,
    line.warnings.map((w) => w.code).join(" "),
    line.error,
    model,
  ];
}

export function singleCsv(result: PredictionResult): string {
  const line: Line = {
    row: 1,
    input: result.input,
    prediction: result.prediction,
    status: result.input_assessment.status,
    distance: result.input_assessment.nearest_distance,
    warnings: result.warnings,
    error: null,
  };
  return toCsv(HEADER, [cells(line, result.model.name)]);
}

export function batchCsv(result: BatchResult): string {
  return toCsv(
    HEADER,
    result.rows.map((r) =>
      cells(
        { ...r, status: r.input_status, distance: r.nearest_distance },
        result.model.name,
      ),
    ),
  );
}
