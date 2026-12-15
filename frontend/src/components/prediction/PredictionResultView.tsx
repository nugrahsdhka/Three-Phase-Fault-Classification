import type { ReactNode } from "react";
import type { MeasurementKey, PredictionResult } from "../../types/api";
import { cn } from "../../utilities/cn";
import { formatNumber } from "../../utilities/measurement";
import { Badge } from "../ui/Badge";
import { Card } from "../ui/Card";

const BITS = ["G", "C", "B", "A"] as const;

function Table({ label, head, children }: { label: string; head: string[]; children: ReactNode }) {
  return (
    <div className="overflow-x-auto">
      <table aria-label={label} className="w-full text-left text-sm">
        <thead className="text-slate-500">
          <tr>
            {head.map((name) => (
              <th key={name} scope="col" className="py-1 pr-4 font-medium">
                {name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">{children}</tbody>
      </table>
    </div>
  );
}

const Cell = ({ children }: { children: ReactNode }) => (
  <td className="py-1.5 pr-4 whitespace-nowrap">{children}</td>
);

export function PredictionResultView({ result }: { result: PredictionResult }) {
  const { prediction, input_assessment: assessment, voting, neighbors, warnings, model } = result;
  const inside = assessment.status === "in_distribution";
  const featureNames = assessment.ranges.map((r) => r.feature);

  return (
    <div className="space-y-4">
      <Card title="Kelas hasil klasifikasi">
        <p className="text-2xl font-semibold">{prediction.label}</p>
        <dl className="mt-3 flex gap-2" aria-label="Bit label">
          {BITS.map((bit) => (
            <div
              key={bit}
              className={cn(
                "w-12 rounded-md border py-1 text-center",
                prediction.bits[bit] ? "border-slate-900 bg-slate-900 text-white" : "border-slate-300",
              )}
            >
              <dt className="text-xs">{bit}</dt>
              <dd className="text-lg font-semibold">{prediction.bits[bit]}</dd>
            </div>
          ))}
        </dl>
        <p className="mt-3 text-sm">
          Fase terlibat menurut label:{" "}
          <strong>{prediction.phases.join(", ") || "tidak ada"}</strong>. Ground:{" "}
          <strong>{prediction.ground_involved ? "ya" : "tidak"}</strong>.
        </p>
        <p className="mt-2 text-xs text-slate-500">
          Ini keluaran model klasifikasi, bukan bukti kondisi listrik di lapangan.
        </p>
      </Card>

      <Card title="Validitas input">
        <Badge tone={inside ? "success" : "danger"}>
          {inside ? "Dalam sebaran data latih" : "Di luar sebaran data latih"}
        </Badge>
        <p className="mt-2 text-sm text-slate-600">
          Dinilai terpisah dari kelas di atas. Status dalam sebaran tidak menjamin kelasnya benar.
        </p>
        <p className="mt-2 text-sm">
          Jarak ke sampel latih terdekat {formatNumber(assessment.nearest_distance)} (ambang{" "}
          {formatNumber(assessment.distance_threshold)}).
        </p>
        <div className="mt-3">
          <Table label="Rentang input" head={["Fitur", "Nilai", "Rentang data latih", "Status"]}>
            {assessment.ranges.map((r) => (
              <tr key={r.feature}>
                <Cell>{r.feature}</Cell>
                <Cell>{r.value}</Cell>
                <Cell>
                  {formatNumber(r.min)} s.d. {formatNumber(r.max)}
                </Cell>
                <Cell>{r.within ? "di dalam" : <strong className="text-rose-700">di luar</strong>}</Cell>
              </tr>
            ))}
          </Table>
        </div>
      </Card>

      <Card title="Peringatan">
        {warnings.length === 0 ? (
          <p className="text-sm text-slate-600">
            Tidak ada peringatan otomatis. Hasil tetap bisa salah.
          </p>
        ) : (
          <ul className="list-disc space-y-1 pl-5 text-sm text-amber-900">
            {warnings.map((w) => (
              <li key={w.code}>{w.message}</li>
            ))}
          </ul>
        )}
      </Card>

      <Card title={`Voting tetangga (k=${voting.k}, bobot ${voting.weights})`}>
        <Table label="Voting tetangga" head={["Kelas", "Tetangga", "Bagian suara"]}>
          {voting.distribution.map((vote) => (
            <tr key={vote.label}>
              <Cell>{vote.label}</Cell>
              <Cell>{vote.count}</Cell>
              <Cell>{formatNumber(vote.share * 100)}%</Cell>
            </tr>
          ))}
        </Table>
        <p className="mt-2 text-xs text-slate-500">
          Bagian suara adalah komposisi tetangga yang ikut memilih, bukan probabilitas hasil ini
          benar.
          {voting.k === 1 && " Dengan k=1, satu tetangga menentukan kelas sehingga selalu 100%."}
        </p>
      </Card>

      <Card title={`${neighbors.length} tetangga terdekat`}>
        <Table label="Jarak tetangga" head={["#", "Kelas", "Jarak", "Ikut voting", "Asal data"]}>
          {neighbors.map((n) => (
            <tr key={n.rank}>
              <Cell>{n.rank}</Cell>
              <Cell>{n.label}</Cell>
              <Cell>{formatNumber(n.distance)}</Cell>
              <Cell>{n.used_in_vote ? "ya" : "tidak"}</Cell>
              <Cell>{n.synthetic ? "rotasi fasa (sintetis)" : "dataset asli"}</Cell>
            </tr>
          ))}
        </Table>
        <details className="mt-3 text-sm">
          <summary className="cursor-pointer text-sky-700">Nilai pengukuran tetangga</summary>
          <Table label="Nilai tetangga" head={["#", ...featureNames]}>
            {neighbors.map((n) => (
              <tr key={n.rank}>
                <Cell>{n.rank}</Cell>
                {featureNames.map((name) => (
                  <Cell key={name}>
                    {formatNumber(n.values[name.toLowerCase() as MeasurementKey])}
                  </Cell>
                ))}
              </tr>
            ))}
          </Table>
        </details>
        <p className="mt-2 text-xs text-slate-500">
          Jarak {model.metric} pada fitur yang sudah distandardisasi. Model {model.name}, fitur{" "}
          {model.feature_set}.
        </p>
      </Card>
    </div>
  );
}
