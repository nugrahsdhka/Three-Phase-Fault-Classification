import type { Fault } from "../../types/api";
import { cn } from "../../utilities/cn";
import { FaultSchematic } from "./FaultSchematic";

const BITS = ["G", "C", "B", "A"] as const;

/** Kelas, bit, fase, dan skema; dipakai hasil tunggal dan detail baris batch. */
export function FaultSummary({ fault }: { fault: Fault }) {
  return (
    <div>
      <p className="text-2xl font-semibold">{fault.label}</p>
      <dl className="mt-3 flex gap-2" aria-label="Bit label">
        {BITS.map((bit) => (
          <div
            key={bit}
            className={cn(
              "w-12 rounded-md border py-1 text-center",
              fault.bits[bit] ? "border-slate-900 bg-slate-900 text-white" : "border-slate-300",
            )}
          >
            <dt className="text-xs">{bit}</dt>
            <dd className="text-lg font-semibold">{fault.bits[bit]}</dd>
          </div>
        ))}
      </dl>
      <p className="my-3 text-sm">
        Fase terlibat menurut label: <strong>{fault.phases.join(", ") || "tidak ada"}</strong>.
        Ground: <strong>{fault.ground_involved ? "ya" : "tidak"}</strong>.
      </p>
      <FaultSchematic fault={fault} />
    </div>
  );
}
