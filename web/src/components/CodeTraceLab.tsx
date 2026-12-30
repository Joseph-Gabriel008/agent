import { useEffect, useState } from "react";
import { ChevronLeft, ChevronRight, RotateCcw } from "lucide-react";
import type { CodeTraceSpec } from "../types";
import { CallStack3D } from "./CallStack3D";

export function CodeTraceLab({ trace }: { trace: CodeTraceSpec }) {
  const [step, setStep] = useState(0);

  useEffect(() => {
    setStep(0);
  }, [trace.title]);

  const total = trace.steps.length;
  const cur = trace.steps[Math.min(step, total - 1)];

  return (
    <div className="academy-card overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-700/40 px-6 py-4">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-[#C9A24B]">
            Interactive Execution Lab
          </p>
          <h3 className="mt-0.5 text-base font-semibold text-white">
            {trace.title}
          </h3>
        </div>
        <div className="flex items-center gap-2">
          <span className="mr-2 font-mono text-xs text-slate-400">
            Step {step + 1} / {total}
          </span>
          <button
            type="button"
            disabled={step === 0}
            onClick={() => setStep((s) => Math.max(0, s - 1))}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-700 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-[#C9A24B]/60 disabled:opacity-35"
          >
            <ChevronLeft className="h-3.5 w-3.5" /> Prev
          </button>
          <button
            type="button"
            disabled={step >= total - 1}
            onClick={() => setStep((s) => Math.min(total - 1, s + 1))}
            className="inline-flex items-center gap-1 rounded-lg bg-[#C9A24B] px-3.5 py-1.5 text-xs font-semibold text-[#0B1120] transition hover:bg-[#E6C982] disabled:opacity-35"
          >
            Next <ChevronRight className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={() => setStep(0)}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-700 px-2.5 py-1.5 text-xs text-slate-300 transition hover:border-slate-500"
            title="Reset trace"
          >
            <RotateCcw className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      <div className="grid gap-6 p-6 lg:grid-cols-12">
        <div className="lg:col-span-5">
          <div className="overflow-x-auto rounded-xl border border-slate-800 bg-[#070B14] py-3 font-mono text-[13px]">
            {trace.code.map((line, idx) => {
              const active = idx === cur.line;
              return (
                <div
                  key={idx}
                  className={`flex gap-4 px-4 py-1 transition ${
                    active
                      ? "border-l-2 border-[#C9A24B] bg-[#C9A24B]/15 text-[#FEF3C7]"
                      : "border-l-2 border-transparent text-slate-400"
                  }`}
                >
                  <span className="w-4 select-none text-right text-slate-600">
                    {idx + 1}
                  </span>
                  <span className="whitespace-pre">{line}</span>
                </div>
              );
            })}
          </div>

          <div className="mt-4 rounded-xl border border-slate-800 bg-[#0B1120]/70 p-4">
            <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-400">
              Memory & Output
            </p>
            <div className="mt-3 flex flex-wrap gap-2">
              {Object.entries(cur.vars).map(([k, v]) => (
                <span
                  key={k}
                  className="rounded-md border border-[#C9A24B]/25 bg-[#C9A24B]/10 px-2.5 py-1 font-mono text-xs text-[#E6C982]"
                >
                  {k} = {v}
                </span>
              ))}
            </div>
            {cur.out && (
              <div className="mt-3 rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3 py-2 font-mono text-xs text-emerald-300">
                stdout: {cur.out}
              </div>
            )}
            <p className="mt-3 text-xs leading-relaxed text-slate-300">
              {cur.note}
            </p>
          </div>
        </div>

        <div className="lg:col-span-7">
          <CallStack3D stack={cur.stack} />
        </div>
      </div>
    </div>
  );
}
