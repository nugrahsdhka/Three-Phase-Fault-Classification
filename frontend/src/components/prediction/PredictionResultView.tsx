import type { MeasurementKey, PredictionResult } from "../../types/api";
import { downloadCsv } from "../../utilities/csv";
import { singleCsv } from "../../utilities/exportResults";
import { formatNumber } from "../../utilities/measurement";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";
import { Card } from "../ui/Card";
import { Cell, Table } from "../ui/Table";
import { FaultSummary } from "./FaultSummary";

export function PredictionResultView({ result }: { result: PredictionResult }) {
  const { prediction, input_assessment: assessment, voting, neighbors, warnings, model } = result;
  const inside = assessment.status === "in_distribution";
  const featureNames = assessment.ranges.map((r) => r.feature);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <Badge tone={result.saved ? "success" : "neutral"}>
          {result.saved ? "Tersimpan di riwayat" : "Tidak disimpan"}
        </Badge>
        <Button onClick={() => downloadCsv("phaseguard_hasil.csv", singleCsv(result))}>
          Ekspor CSV
        </Button>
      </div>

      <Card title="Kelas hasil klasifikasi">
        <FaultSummary fault={prediction} />
      </Card>

      <Card title="Penjelasan">
        <ul className="space-y-1 text-sm">
          {result.explanation.map((sentence) => (
            <li key={sentence}>{sentence}</li>
          ))}
        </ul>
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
