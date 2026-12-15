import type { Fault } from "../../types/api";
import { cn } from "../../utilities/cn";

const Y = { A: 24, B: 56, C: 88 } as const;
const GROUND_Y = 128;
const FAULT_X = 200;

/** Ilustrasi arti label, bukan gambar kondisi jaringan yang terukur. */
export function FaultSchematic({ fault }: { fault: Fault }) {
  const involved = (["A", "B", "C"] as const).filter((p) => fault.phases.includes(p));
  const description =
    involved.length === 0
      ? "Skema label: tiga fasa tanpa hubungan gangguan."
      : `Skema label: fasa ${involved.join(", ")} terhubung${fault.ground_involved ? " ke ground" : ""}.`;
  const top = involved.length ? Y[involved[0]] : 0;
  const bottom = fault.ground_involved ? GROUND_Y : involved.length ? Y[involved.at(-1)!] : 0;

  return (
    <figure>
      <svg viewBox="0 0 320 156" role="img" aria-label={description} className="w-full max-w-sm">
        {(["A", "B", "C"] as const).map((phase) => {
          const hit = involved.includes(phase);
          return (
            <g key={phase} data-phase={phase} data-involved={hit}>
              <text x="4" y={Y[phase] + 4} className={cn("text-xs", hit && "font-bold")}>
                {phase}
              </text>
              <line
                x1="20"
                x2="312"
                y1={Y[phase]}
                y2={Y[phase]}
                strokeWidth={hit ? 3 : 1.5}
                className={hit ? "stroke-red-700" : "stroke-slate-400"}
              />
            </g>
          );
        })}
        {involved.length > 0 && (
          <g data-testid="fault-link">
            <line
              x1={FAULT_X}
              x2={FAULT_X}
              y1={top}
              y2={bottom}
              strokeWidth="2"
              strokeDasharray="5 3"
              className="stroke-red-700"
            />
            {involved.map((phase) => (
              <circle key={phase} cx={FAULT_X} cy={Y[phase]} r="5" className="fill-red-700" />
            ))}
          </g>
        )}
        <g
          strokeWidth="2"
          className={fault.ground_involved ? "stroke-red-700" : "stroke-slate-400"}
        >
          <line x1={FAULT_X - 16} x2={FAULT_X + 16} y1={GROUND_Y} y2={GROUND_Y} />
          <line x1={FAULT_X - 10} x2={FAULT_X + 10} y1={GROUND_Y + 7} y2={GROUND_Y + 7} />
          <line x1={FAULT_X - 4} x2={FAULT_X + 4} y1={GROUND_Y + 14} y2={GROUND_Y + 14} />
        </g>
        <text x={FAULT_X + 24} y={GROUND_Y + 10} className="text-xs">
          G
        </text>
      </svg>
      <figcaption className="text-xs text-slate-500">
        Skema arti label hasil klasifikasi, bukan gambaran kondisi jaringan yang terukur.
      </figcaption>
    </figure>
  );
}
