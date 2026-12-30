import { useCallback, useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  AlertCircle,
  ArrowRight,
  BookOpen,
  CheckCircle2,
  ClipboardCheck,
  Compass,
  LogOut,
  TrendingUp,
} from "lucide-react";
import { api } from "../api";
import type {
  CodeTraceSpec,
  ConceptId,
  CycleResponse,
  LangCode,
  LessonData,
  QuizQuestion,
  QuizSubmitResponse,
  SampleAccount,
  StudentDashboard,
  StudentProfile,
} from "../types";
import { AcademyHero3D } from "./AcademyHero3D";
import { CodeTraceLab } from "./CodeTraceLab";
import { KnowledgeGraph3D } from "./KnowledgeGraph3D";

const CONCEPTS: ConceptId[] = ["variables", "conditions", "loops", "functions", "recursion"];

function cap(s: string) {
  return s ? s[0].toUpperCase() + s.slice(1) : s;
}

export function StudentPortal({ offline }: { offline: boolean }) {
  const [student, setStudent] = useState<StudentProfile | null>(null);
  const [dashboard, setDashboard] = useState<StudentDashboard | null>(null);
  const [samples, setSamples] = useState<SampleAccount[]>([]);

  const [idInput, setIdInput] = useState("CS-01");
  const [pinInput, setPinInput] = useState("");
  const [authError, setAuthError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [tab, setTab] = useState<"curriculum" | "assessment" | "analytics" | "transcript">(
    "curriculum"
  );
  const [lang, setLang] = useState<LangCode>("en");
  const [selected, setSelected] = useState<ConceptId>("variables");
  const [strategy, setStrategy] = useState<"concise_example" | "trace_walkthrough">(
    "concise_example"
  );
  const [lesson, setLesson] = useState<LessonData | null>(null);
  const [traceSpec, setTraceSpec] = useState<CodeTraceSpec | null>(null);
  const [cycle, setCycle] = useState<CycleResponse | null>(null);

  // Assessment state
  const [quizTopic, setQuizTopic] = useState<ConceptId>("variables");
  const [questions, setQuestions] = useState<QuizQuestion[]>([]);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [quizResult, setQuizResult] = useState<QuizSubmitResponse | null>(null);

  useEffect(() => {
    api.sampleAccounts().then(setSamples).catch(() => {});
  }, []);

  const loadLesson = useCallback(async (c: ConceptId, l: LangCode, strat: string) => {
    const res = await api.lesson(c, l, strat);
    setLesson(res.lesson);
    setTraceSpec(res.trace);
  }, []);

  const loadDashboard = useCallback(
    async (sid: string, pickInitial = false) => {
      const dash = await api.dashboard(sid);
      setDashboard(dash);
      setStudent(dash.student);
      if (pickInitial) {
        const init = dash.current_concept;
        setSelected(init);
        setQuizTopic(dash.priorities[0]?.concept ?? init);
        setLang(dash.student.lang);
        await loadLesson(init, dash.student.lang, "concise_example");
      }
    },
    [loadLesson]
  );

  const handleSignIn = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setAuthError(null);
    try {
      const res = await api.studentLogin(idInput.trim(), pinInput.trim());
      setStudent(res.student);
      await loadDashboard(res.student.id, true);
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Sign in failed.");
    } finally {
      setBusy(false);
    }
  };

  const handleSelectConcept = async (c: ConceptId) => {
    setSelected(c);
    setBusy(true);
    try {
      await loadLesson(c, lang, strategy);
    } finally {
      setBusy(false);
    }
  };

  const handleDiagnose = async () => {
    if (!student) return;
    setBusy(true);
    try {
      const res = await api.runCycle(student.id, selected, lang, offline);
      setCycle(res);
      setSelected(res.lesson.concept);
      setLesson(res.lesson);
      setTraceSpec(res.trace);
      await loadDashboard(student.id, false);
    } finally {
      setBusy(false);
    }
  };

  const handleLangSwitch = async (next: LangCode) => {
    if (!student || next === lang) return;
    setLang(next);
    await api.setLanguage(student.id, next);
    await loadLesson(selected, next, strategy);
  };

  const handleStartQuiz = async () => {
    if (!student) return;
    setBusy(true);
    setQuizResult(null);
    setAnswers({});
    try {
      const res = await api.startQuiz(student.id, quizTopic, "full");
      setQuestions(res.questions);
    } finally {
      setBusy(false);
    }
  };

  const handleSubmitQuiz = async () => {
    if (!student || questions.length === 0) return;
    setBusy(true);
    try {
      const res = await api.submitQuiz(student.id, {
        concept: quizTopic,
        mode: "full",
        question_ids: questions.map((q) => q.id),
        answers,
        lang,
        offline,
      });
      setQuizResult(res);
      await loadDashboard(student.id, false);
    } finally {
      setBusy(false);
    }
  };

  const handleSignOut = async () => {
    if (student) {
      api.endTurn(student.id).catch(() => {});
    }
    setStudent(null);
    setDashboard(null);
    setCycle(null);
    setQuestions([]);
    setQuizResult(null);
  };

  // ---------------- SIGN-IN SCREEN ----------------
  if (!student || !dashboard) {
    return (
      <section className="relative mx-auto max-w-6xl overflow-hidden px-6 py-14 lg:py-20">
        <AcademyHero3D className="absolute inset-0 opacity-90" />
        <div className="relative z-10 grid items-center gap-12 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <p className="text-xs font-semibold uppercase tracking-[0.28em] text-[#C9A24B]">
              Department of Computer Science
            </p>
            <h1 className="font-display mt-4 text-5xl font-bold leading-[1.08] tracking-tight text-white lg:text-6xl">
              Master foundations before advancing.
            </h1>
            <p className="mt-6 max-w-xl text-base leading-relaxed text-slate-300">
              GapFinder Academy diagnoses hidden prerequisite weaknesses across core
              computing topics, guides you through interactive 3D execution traces, and
              builds a calm, structured path to mastery.
            </p>
            <div className="mt-8 grid max-w-md grid-cols-3 gap-6 border-t border-slate-700/60 pt-6">
              <div>
                <p className="font-display text-3xl font-bold text-[#E6C982]">5</p>
                <p className="text-xs text-slate-400">Core Modules</p>
              </div>
              <div>
                <p className="font-display text-3xl font-bold text-[#E6C982]">50</p>
                <p className="text-xs text-slate-400">Exam Items</p>
              </div>
              <div>
                <p className="font-display text-3xl font-bold text-[#E6C982]">3D</p>
                <p className="text-xs text-slate-400">Trace Studio</p>
              </div>
            </div>
          </div>

          <div className="lg:col-span-5">
            <div className="academy-card-gold p-8 shadow-2xl">
              <h2 className="font-display text-3xl font-bold text-white">Scholar Sign In</h2>
              <p className="mt-1 text-sm text-slate-400">
                Enter your academy ID and passcode to resume coursework.
              </p>

              <form onSubmit={handleSignIn} className="mt-6 space-y-4">
                <div>
                  <label className="mb-1.5 block text-xs font-medium text-slate-300">
                    Student ID
                  </label>
                  <input
                    value={idInput}
                    onChange={(e) => setIdInput(e.target.value)}
                    placeholder="CS-01"
                    className="w-full rounded-xl border border-slate-700 bg-[#0B1120]/90 px-4 py-3 text-sm text-white outline-none transition focus:border-[#C9A24B]"
                  />
                </div>
                <div>
                  <label className="mb-1.5 block text-xs font-medium text-slate-300">
                    Passcode
                  </label>
                  <input
                    type="password"
                    value={pinInput}
                    onChange={(e) => setPinInput(e.target.value)}
                    placeholder="••••"
                    className="w-full rounded-xl border border-slate-700 bg-[#0B1120]/90 px-4 py-3 text-sm text-white outline-none transition focus:border-[#C9A24B]"
                  />
                </div>
                {authError && (
                  <p className="flex items-center gap-2 text-xs text-rose-400">
                    <AlertCircle className="h-4 w-4" /> {authError}
                  </p>
                )}
                <button
                  type="submit"
                  disabled={busy}
                  className="mt-2 flex w-full items-center justify-center gap-2 rounded-xl bg-[#C9A24B] px-5 py-3 text-sm font-semibold text-[#0B1120] transition hover:bg-[#E6C982] disabled:opacity-60"
                >
                  {busy ? "Verifying…" : "Enter Academy Portal"}
                  <ArrowRight className="h-4 w-4" />
                </button>
              </form>

              {samples.length > 0 && (
                <details className="mt-6 border-t border-slate-700/50 pt-4">
                  <summary className="cursor-pointer text-xs font-medium text-slate-400 hover:text-[#E6C982]">
                    Registered sample scholars
                  </summary>
                  <div className="mt-3 grid gap-1.5">
                    {samples.map((s) => (
                      <button
                        key={s.id}
                        type="button"
                        onClick={() => {
                          setIdInput(s.id);
                          setPinInput(s.pin);
                        }}
                        className="flex items-center justify-between rounded-lg border border-slate-800 bg-[#0B1120]/60 px-3 py-2 text-left text-xs transition hover:border-[#C9A24B]/50"
                      >
                        <span className="font-medium text-slate-200">
                          {s.id} · {s.nickname}
                        </span>
                        <span className="font-mono text-slate-500">PIN {s.pin}</span>
                      </button>
                    ))}
                  </div>
                </details>
              )}
            </div>
          </div>
        </div>
      </section>
    );
  }

  // ---------------- SIGNED-IN PORTAL ----------------
  const radarData = CONCEPTS.map((c) => {
    const row = dashboard.mastery.find((m) => m.concept_id === c);
    return {
      topic: cap(c),
      score: row?.best_score != null ? Math.round((row.best_score / 5) * 100) : 0,
    };
  });

  const comparisonData = dashboard.mastery
    .filter((m) => m.baseline_score != null)
    .map((m) => ({
      topic: cap(m.concept_id),
      Initial: m.baseline_score,
      Best: m.best_score,
    }));

  const currentRow = dashboard.mastery.find((m) => m.concept_id === selected);

  return (
    <div className="mx-auto max-w-7xl space-y-8 px-6 py-8">
      {/* Spacious Academy Scholar Header */}
      <div className="flex flex-wrap items-end justify-between gap-6 border-b border-slate-800 pb-6">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-[#C9A24B]">
            {student.department} · {student.id}
          </p>
          <h1 className="font-display mt-1 text-4xl font-bold text-white">
            Welcome back, {student.nickname}
          </h1>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="flex rounded-xl border border-slate-700/70 bg-slate-900/70 p-1">
            {(["en", "tanglish"] as LangCode[]).map((l) => (
              <button
                key={l}
                type="button"
                onClick={() => handleLangSwitch(l)}
                className={`rounded-lg px-3.5 py-1.5 text-xs font-medium transition ${
                  lang === l
                    ? "bg-[#C9A24B] text-[#0B1120]"
                    : "text-slate-300 hover:text-white"
                }`}
              >
                {l === "en" ? "English" : "Tanglish"}
              </button>
            ))}
          </div>
          <button
            type="button"
            onClick={handleSignOut}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 px-3.5 py-2 text-xs font-medium text-slate-300 transition hover:border-slate-500 hover:text-white"
          >
            <LogOut className="h-3.5 w-3.5" /> Sign Out
          </button>
        </div>
      </div>

      {/* Calm, airy KPI Row */}
      <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {[
          {
            label: "Readiness Index",
            value: `${dashboard.readiness.score}%`,
            sub: dashboard.readiness.tier,
          },
          {
            label: "Core Mastery",
            value: `${dashboard.readiness.mastered} / 5`,
            sub: "Curriculum completed",
          },
          {
            label: "Assessment Average",
            value: `${dashboard.readiness.accuracy_pct}%`,
            sub: `${dashboard.attempts.length} recorded attempt(s)`,
          },
          {
            label: "Recommended Focus",
            value: cap(dashboard.priorities[0]?.concept ?? selected),
            sub: `Est. ~${dashboard.priorities[0]?.est_minutes ?? 15} min session`,
          },
        ].map((item) => (
          <div key={item.label} className="academy-card px-6 py-5">
            <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-400">
              {item.label}
            </p>
            <p className="font-display mt-2 text-3xl font-bold text-white">
              {item.value}
            </p>
            <p className="mt-1 text-xs text-[#C9A24B]">{item.sub}</p>
          </div>
        ))}
      </div>

      {/* Section Navigation */}
      <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
        {[
          { id: "curriculum", label: "Curriculum", icon: Compass },
          { id: "assessment", label: "Assessment", icon: ClipboardCheck },
          { id: "analytics", label: "Analytics", icon: TrendingUp },
          { id: "transcript", label: "Transcript", icon: BookOpen },
        ].map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => setTab(id as typeof tab)}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-medium transition ${
              tab === id
                ? "bg-[#C9A24B]/15 text-[#FEF3C7] ring-1 ring-[#C9A24B]/40"
                : "text-slate-400 hover:bg-slate-800/50 hover:text-white"
            }`}
          >
            <Icon className="h-4 w-4" />
            {label}
          </button>
        ))}
      </div>

      {/* ---------------- TAB: CURRICULUM ---------------- */}
      {tab === "curriculum" && (
        <div className="space-y-8">
          <KnowledgeGraph3D
            mastery={dashboard.mastery}
            activeConcept={selected}
            onSelectConcept={handleSelectConcept}
            height={360}
          />

          <div className="grid gap-8 lg:grid-cols-12">
            <div className="space-y-6 lg:col-span-8">
              <div className="academy-card p-7">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-[#C9A24B]">
                      Module · {cap(selected)}
                    </p>
                    <h2 className="font-display mt-1 text-3xl font-bold text-white">
                      {lesson?.title ?? cap(selected)}
                    </h2>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      disabled={busy}
                      onClick={handleDiagnose}
                      className="rounded-xl bg-[#C9A24B] px-4 py-2 text-xs font-semibold text-[#0B1120] transition hover:bg-[#E6C982] disabled:opacity-50"
                    >
                      {busy ? "Analyzing…" : "Diagnose Gap & Plan"}
                    </button>
                    <div className="flex rounded-xl border border-slate-700 bg-[#0B1120] p-0.5 text-xs">
                      {(["concise_example", "trace_walkthrough"] as const).map((s) => (
                        <button
                          key={s}
                          type="button"
                          onClick={() => {
                            setStrategy(s);
                            loadLesson(selected, lang, s);
                          }}
                          className={`rounded-lg px-3 py-1.5 font-medium transition ${
                            strategy === s ? "bg-slate-700 text-white" : "text-slate-400"
                          }`}
                        >
                          {s === "concise_example" ? "Brief" : "Deep Trace"}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>

                {currentRow?.flagged_for_faculty === 1 && (
                  <div className="mt-5 rounded-xl border border-rose-500/35 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
                    Further automated retries are paused on this module after two attempts.
                    Schedule a brief office-hours review with your instructor to unlock a fresh
                    assessment.
                  </div>
                )}

                {cycle?.catchup && (
                  <div className="mt-5 rounded-xl border border-[#C9A24B]/30 bg-[#C9A24B]/10 px-4 py-3 text-sm text-[#FEF3C7]">
                    {cycle.catchup.welcome_message}
                  </div>
                )}

                <p className="mt-5 text-[15px] leading-relaxed text-slate-200">
                  {lesson?.explanation}
                </p>

                <pre className="mt-5 overflow-x-auto rounded-xl border border-slate-800 bg-[#070B14] p-4 font-mono text-[13px] text-slate-200">
                  <code>{lesson?.code_example}</code>
                </pre>

                <div className="mt-5 border-t border-slate-800 pt-4 text-sm text-[#E6C982]">
                  <span className="font-semibold">Key Principle: </span>
                  {lesson?.takeaway}
                </div>
              </div>

              {traceSpec && <CodeTraceLab trace={traceSpec} />}
            </div>

            <div className="space-y-6 lg:col-span-4">
              {cycle?.plan && (
                <div className="academy-card-gold p-6">
                  <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#C9A24B]">
                    Tailored Recovery Plan
                  </p>
                  <p className="mt-1 text-xs text-slate-400">
                    Estimated duration: ~{cycle.plan.estimated_minutes} minutes
                  </p>
                  <ol className="mt-4 space-y-3 text-sm text-slate-200">
                    {cycle.plan.steps.map((stLine, idx) => (
                      <li key={idx} className="leading-relaxed">
                        {stLine}
                      </li>
                    ))}
                  </ol>
                </div>
              )}

              <div className="academy-card p-6">
                <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#C9A24B]">
                  Priority Sequence
                </p>
                <div className="mt-4 divide-y divide-slate-800">
                  {dashboard.priorities.map((p) => (
                    <button
                      key={p.concept}
                      type="button"
                      onClick={() => handleSelectConcept(p.concept)}
                      className="flex w-full items-center justify-between py-3 text-left transition hover:text-[#E6C982]"
                    >
                      <div>
                        <p className="text-sm font-medium text-white">{cap(p.concept)}</p>
                        <p className="text-xs text-slate-400">
                          {p.status} · ~{p.est_minutes} min
                        </p>
                      </div>
                      <span className="font-mono text-xs text-slate-300">
                        {p.best_score != null ? `${p.best_score}/5` : "—"}
                      </span>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ---------------- TAB: ASSESSMENT ---------------- */}
      {tab === "assessment" && (
        <div className="mx-auto max-w-3xl space-y-6">
          <div className="academy-card flex flex-wrap items-center justify-between gap-4 p-6">
            <div>
              <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#C9A24B]">
                Mastery Assessment
              </p>
              <p className="mt-1 text-sm text-slate-300">
                5 conceptual questions · Passing threshold: 4 / 5
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <select
                value={quizTopic}
                onChange={(e) => {
                  setQuizTopic(e.target.value as ConceptId);
                  setQuestions([]);
                  setQuizResult(null);
                }}
                className="rounded-xl border border-slate-700 bg-[#0B1120] px-4 py-2.5 text-sm text-white outline-none focus:border-[#C9A24B]"
              >
                {CONCEPTS.map((c) => (
                  <option key={c} value={c}>
                    {cap(c)}
                  </option>
                ))}
              </select>
              <button
                type="button"
                disabled={busy}
                onClick={handleStartQuiz}
                className="rounded-xl bg-[#C9A24B] px-5 py-2.5 text-sm font-semibold text-[#0B1120] transition hover:bg-[#E6C982]"
              >
                {busy ? "Preparing…" : "Begin Assessment"}
              </button>
            </div>
          </div>

          {questions.map((q, idx) => (
            <div key={q.id} className="academy-card p-6">
              <p className="text-base font-medium text-white">
                {idx + 1}. {q.prompt}
              </p>
              {q.code_snippet && (
                <pre className="mt-4 overflow-x-auto rounded-xl border border-slate-800 bg-[#070B14] p-4 font-mono text-[13px] text-slate-200">
                  <code>{q.code_snippet}</code>
                </pre>
              )}
              <div className="mt-4 space-y-2.5">
                {q.options.map((opt) => {
                  const chosen = answers[q.id] === opt.id;
                  return (
                    <button
                      key={opt.id}
                      type="button"
                      onClick={() => setAnswers((a) => ({ ...a, [q.id]: opt.id }))}
                      className={`flex w-full items-center gap-3 rounded-xl border px-4 py-3 text-left text-sm transition ${
                        chosen
                          ? "border-[#C9A24B] bg-[#C9A24B]/15 text-[#FEF3C7]"
                          : "border-slate-800 bg-[#0B1120]/60 text-slate-300 hover:border-slate-600"
                      }`}
                    >
                      <span className="font-mono text-xs font-semibold text-[#C9A24B]">
                        {opt.id}
                      </span>
                      <span>{opt.text}</span>
                    </button>
                  );
                })}
              </div>
              <p className="mt-4 text-xs text-slate-400">
                Hint: {lang === "tanglish" ? q.hint_tanglish : q.hint_en}
              </p>
            </div>
          ))}

          {questions.length > 0 && (
            <button
              type="button"
              disabled={busy}
              onClick={handleSubmitQuiz}
              className="w-full rounded-xl bg-[#C9A24B] px-6 py-3.5 text-sm font-semibold text-[#0B1120] transition hover:bg-[#E6C982]"
            >
              Submit Assessment for Evaluation
            </button>
          )}

          {quizResult && (
            <div
              className={`rounded-2xl border p-6 ${
                quizResult.grade.passed
                  ? "border-emerald-500/40 bg-emerald-500/10"
                  : "border-amber-500/40 bg-amber-500/10"
              }`}
            >
              <div className="flex items-center gap-2 text-lg font-semibold text-white">
                <CheckCircle2
                  className={`h-5 w-5 ${
                    quizResult.grade.passed ? "text-emerald-400" : "text-amber-400"
                  }`}
                />
                Score: {quizResult.grade.score} / {quizResult.grade.total} (
                {quizResult.grade.percent}%) —{" "}
                {quizResult.grade.passed ? "Mastery Achieved" : "Review Recommended"}
              </div>
              {quizResult.outcome.unlock_next && (
                <p className="mt-2 text-sm text-emerald-200">
                  Unlocked next module: {cap(quizResult.outcome.unlock_next)}
                </p>
              )}
              {quizResult.outcome.trace_back_to && (
                <p className="mt-2 text-sm text-amber-200">
                  Recommended prerequisite review: {cap(quizResult.outcome.trace_back_to)}
                </p>
              )}
              <ul className="mt-4 space-y-2 text-sm text-slate-200">
                {(lang === "tanglish"
                  ? quizResult.grade.explanations_tanglish
                  : quizResult.grade.explanations_en
                ).map((line, i) => (
                  <li key={i}>• {line}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* ---------------- TAB: ANALYTICS ---------------- */}
      {tab === "analytics" && (
        <div className="grid gap-8 lg:grid-cols-2">
          <div className="academy-card p-6">
            <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#C9A24B]">
              Mastery Profile
            </p>
            <div className="mt-4 h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <RadarChart data={radarData}>
                  <PolarGrid stroke="#334155" />
                  <PolarAngleAxis dataKey="topic" tick={{ fill: "#CBD5E1", fontSize: 12 }} />
                  <PolarRadiusAxis domain={[0, 100]} tick={{ fill: "#64748B", fontSize: 10 }} />
                  <Radar
                    dataKey="score"
                    stroke="#C9A24B"
                    fill="#C9A24B"
                    fillOpacity={0.28}
                  />
                </RadarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="academy-card p-6">
            <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#C9A24B]">
              Initial vs Best Performance
            </p>
            <div className="mt-4 h-72 w-full">
              {comparisonData.length === 0 ? (
                <div className="flex h-full items-center justify-center text-sm text-slate-400">
                  Complete an assessment to view progress comparisons.
                </div>
              ) : (
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={comparisonData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                    <XAxis dataKey="topic" tick={{ fill: "#CBD5E1", fontSize: 12 }} />
                    <YAxis domain={[0, 5]} tick={{ fill: "#94A3B8", fontSize: 11 }} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0B1120",
                        borderColor: "#334155",
                        color: "#F1F5F9",
                      }}
                    />
                    <Bar dataKey="Initial" fill="#475569" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="Best" fill="#10B981" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              )}
            </div>
          </div>
        </div>
      )}

      {/* ---------------- TAB: TRANSCRIPT ---------------- */}
      {tab === "transcript" && (
        <div className="grid gap-8 lg:grid-cols-12">
          <div className="academy-card overflow-x-auto p-6 lg:col-span-7">
            <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#C9A24B]">
              Assessment History
            </p>
            <table className="mt-4 w-full text-left text-sm">
              <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
                <tr>
                  <th className="py-3">Module</th>
                  <th className="py-3">Score</th>
                  <th className="py-3">Status</th>
                  <th className="py-3">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {dashboard.attempts.map((a) => (
                  <tr key={a.id}>
                    <td className="py-3 font-medium text-white">{cap(a.concept_id)}</td>
                    <td className="py-3 font-mono text-slate-300">
                      {a.score} / {a.total}
                    </td>
                    <td className="py-3">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                          a.passed === 1
                            ? "bg-emerald-500/15 text-emerald-300"
                            : "bg-amber-500/15 text-amber-300"
                        }`}
                      >
                        {a.passed === 1 ? "Passed" : "Review"}
                      </span>
                    </td>
                    <td className="py-3 text-slate-400">{a.created_at.slice(0, 10)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="academy-card p-6 lg:col-span-5">
            <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#C9A24B]">
              Academic Decision Log
            </p>
            <div className="mt-4 space-y-3">
              {dashboard.traces.slice(0, 8).map((t, i) => (
                <div
                  key={i}
                  className="rounded-xl border border-slate-800 bg-[#0B1120]/60 p-3.5 text-xs"
                >
                  <div className="flex items-center justify-between font-medium text-slate-200">
                    <span>
                      {cap(t.agent_name)} · {t.target_concept ?? "general"}
                    </span>
                    <span className="font-mono text-slate-500">{t.latency_ms}ms</span>
                  </div>
                  <p className="mt-1.5 leading-relaxed text-slate-400">{t.reason}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
