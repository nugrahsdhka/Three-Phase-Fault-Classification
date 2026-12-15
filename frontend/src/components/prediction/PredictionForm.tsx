import { useState, type FormEvent } from "react";
import type { MeasurementKey, Measurements } from "../../types/api";
import { parseMeasurement } from "../../utilities/measurement";
import { Button } from "../ui/Button";
import { TextField } from "../ui/TextField";

const GROUPS: { legend: string; fields: [MeasurementKey, string][] }[] = [
  {
    legend: "Arus",
    fields: [
      ["ia", "Ia"],
      ["ib", "Ib"],
      ["ic", "Ic"],
    ],
  },
  {
    legend: "Tegangan",
    fields: [
      ["va", "Va"],
      ["vb", "Vb"],
      ["vc", "Vc"],
    ],
  },
];

const EMPTY: Record<MeasurementKey, string> = { ia: "", ib: "", ic: "", va: "", vb: "", vc: "" };

interface Props {
  disabled: boolean;
  busy: boolean;
  onSubmit: (input: Measurements) => void;
  onChange: () => void;
}

export function PredictionForm({ disabled, busy, onSubmit, onChange }: Props) {
  const [values, setValues] = useState(EMPTY);
  const [invalid, setInvalid] = useState<string[]>([]);

  function update(key: MeasurementKey, value: string) {
    setValues((current) => ({ ...current, [key]: value }));
    setInvalid([]);
    onChange();
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    const input = {} as Measurements;
    const bad: string[] = [];
    for (const [key, label] of GROUPS.flatMap((g) => g.fields)) {
      const parsed = parseMeasurement(values[key]);
      if (parsed === null) bad.push(label);
      else input[key] = parsed;
    }
    setInvalid(bad);
    if (bad.length === 0) onSubmit(input);
  }

  return (
    <form onSubmit={submit} noValidate className="space-y-4">
      {GROUPS.map((group) => (
        <fieldset key={group.legend}>
          <legend className="mb-2 text-sm font-semibold text-slate-600">{group.legend}</legend>
          <div className="grid gap-3 sm:grid-cols-3">
            {group.fields.map(([key, label]) => (
              <TextField
                key={key}
                label={label}
                inputMode="text"
                autoComplete="off"
                aria-invalid={invalid.includes(label)}
                value={values[key]}
                onChange={(e) => update(key, e.target.value)}
              />
            ))}
          </div>
        </fieldset>
      ))}
      {invalid.length > 0 && (
        <p role="alert" className="text-sm text-rose-700">
          Isi {invalid.join(", ")} dengan angka antara -1.000.000 dan 1.000.000.
        </p>
      )}
      <Button type="submit" disabled={disabled}>
        {busy ? "Memproses…" : "Klasifikasikan"}
      </Button>
    </form>
  );
}
