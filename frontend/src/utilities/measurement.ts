// Sama dengan batas teknis backend (app/schemas/inference.py).
export const MEASUREMENT_LIMIT = 1_000_000;

const NUMBER = /^[+-]?(\d+([.,]\d*)?|[.,]\d+)([eE][+-]?\d+)?$/;

/** Koma desimal diterima, seperti pada clasify.py. null berarti tidak sah. */
export function parseMeasurement(text: string): number | null {
  const trimmed = text.trim();
  if (!NUMBER.test(trimmed)) return null;
  const value = Number(trimmed.replace(",", "."));
  return Math.abs(value) <= MEASUREMENT_LIMIT ? value : null;
}

export const formatNumber = (value: number) => String(Number(value.toPrecision(4)));
