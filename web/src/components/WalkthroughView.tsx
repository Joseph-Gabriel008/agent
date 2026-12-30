import { useEffect, useState } from "react";
import { api } from "../api";
import type { ConceptId, MasteryRow, WalkthroughPayload } from "../types";
import { KnowledgeGraph3D } from "./KnowledgeGraph3D";

function buildMap(step: number): MasteryRow[] {
  const mk = (concept_id: ConceptId, status: MasteryRow["status"], best_score: number | null): MasteryRow => ({
    student_id: "CS-DEMO",
    concept_id,
    status,
    attempts: best_score != null ? 1 : 0,
    total_failures: 0,
    retries_used: 0,
    baseline_score: best_score,
    best_score,
    last_score: best_score,
    flagged_for_faculty: 0,
  });

  const rows: Record<ConceptId, MasteryRow> = {
    variables: mk("variables", "mastered", 5),
    conditions: mk("conditions", "mastered", 4),
    loops: mk("loops", "mastered", 4),
    functions: mk("functions", "learning", null),
    recursion: mk("recursion", "learning", null),
  };
  if (step >= 2) rows.recursion = mk("recursion", "weak", 2);
  if (step >= 3) rows.functions = mk("functions", "weak", null);
  if (step >= 6) rows.functions = mk("functions", "mastered", 4);
  if (step >= 7) rows.recursion = mk("recursion", "learning", 2);
  if (step >= 8) rows.recursion = mk("recursion", "mastered", 5);
  return Object.values(rows);
}

export function WalkthroughView() {
  const [data, setData] = useState<WalkthroughPayload | null>(null);
  const [step, setStep] = useState(1);

  useEffect(() => {
    api.walkthrough().then((w) => {
      setData(w);
      setStep(w.steps.length);
    });
  }, []);

  if (!data) {
    return <div className="p-16 text-center text-sm text-slate-400">Loading walkthrough…</div>;
  }

  const total = data.steps.length;
  const active = (data.steps[step - 1]?.target_concept as ConceptId) || "recursion";

  return (
    <div className="mx-auto max-w-7xl space-y-8 px-6 py-8">
      <div className="flex flex-wrap items-end justify-between gap-4 border-b border-slate-800 pb-6">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-[#C9A24B]">
            Recovery Sequence
          </p>
          <h1 className="font-display mt-1 text-4xl font-bold text-white">
            Case Walkthrough
          </h1>
          <p className="mt-2 max-w-2xl text-sm text-slate-400">{data.description}</p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => setStep(1)}
            className="rounded-xl border border-slate-700 px-3.5 py-2 text-xs text-slate-300 hover:border-[#C9A24B]"
          >
            First
          </button>
          <button
            type="button"
            onClick={() => setStep((s) => Math.max(1, s - 1))}
            className="rounded-xl border border-slate-700 px-3.5 py-2 text-xs text-slate-300 hover:border-[#C9A24B]"
          >
            Back
          </button>
          <button
            type="button"
            onClick={() => setStep((s) => Math.min(total, s + 1))}
            className="rounded-xl bg-[#C9A24B] px-4 py-2 text-xs font-semibold text-[#0B1120]"
          >
            Next Step
          </button>
          <button
            type="button"
            onClick={() => setStep(total)}
            className="rounded-xl border border-slate-700 px-3.5 py-2 text-xs text-slate-300 hover:border-[#C9A24B]"
          >
            Show All
          </button>
        </div>
      </div>

      <KnowledgeGraph3D mastery={buildMap(step)} activeConcept={active} height={370} />

      <div className="grid gap-4 md:grid-cols-2">
        {data.steps.slice(0, step).map((s, idx) => (
          <div
            key={idx}
            className={`rounded-2xl border p-5 transition ${
              idx === step - 1
                ? "border-[#C9A24B]/60 bg-[#C9A24B]/10"
                : "border-slate-800 bg-[#11192D]/80"
            }`}
          >
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold uppercase tracking-wider text-[#E6C982]">
                Step {idx + 1} · {s.agent_name}
              </span>
              <span className="font-mono text-slate-400">
                {s.target_concept} · {s.latency_ms}ms
              </span>
            </div>
            <p className="mt-2 text-sm leading-relaxed text-slate-200">{s.reason}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
