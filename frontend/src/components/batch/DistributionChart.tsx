/** Satu seri (jumlah baris per kelas): satu warna, nilai ditulis langsung. */
export function DistributionChart({ data }: { data: { label: string; count: number }[] }) {
  const max = Math.max(...data.map((d) => d.count), 1);
  const total = data.reduce((sum, d) => sum + d.count, 0);
  return (
    <ul aria-label="Distribusi kelas" className="space-y-1.5">
      {data.map(({ label, count }) => (
        <li
          key={label}
          title={`${label}: ${count} baris (${((count / total) * 100).toFixed(1)}%)`}
          className="grid grid-cols-[9rem_1fr] items-center gap-2 text-sm hover:bg-slate-50"
        >
          <span>{label}</span>
          <span className="flex items-center gap-2 border-l border-slate-300">
            <span
              className="block h-3 min-w-0.5 rounded-r bg-[#2a78d6]"
              style={{ width: `calc((100% - 4rem) * ${count / max})` }}
            />
            <span className="text-slate-700 tabular-nums">{count}</span>
          </span>
        </li>
      ))}
    </ul>
  );
}
