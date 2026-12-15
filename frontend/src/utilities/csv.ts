export type CsvCell = string | number | null | undefined;

// Spreadsheet menjalankan teks berawalan ini sebagai rumus.
const FORMULA = /^[=+\-@\t\r]/;

function escape(cell: CsvCell): string {
  if (cell === null || cell === undefined) return "";
  let text = String(cell);
  if (typeof cell === "string" && FORMULA.test(text)) text = `'${text}`;
  return /[",\n\r]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

export const toCsv = (header: string[], rows: CsvCell[][]) =>
  [header, ...rows].map((row) => row.map(escape).join(",")).join("\r\n") + "\r\n";

/** Ekspor dibuat di browser, sehingga tidak ada data yang disimpan di server. */
export function downloadCsv(filename: string, content: string) {
  // BOM agar Excel membaca UTF-8.
  const url = URL.createObjectURL(new Blob(["﻿", content], { type: "text/csv;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}
