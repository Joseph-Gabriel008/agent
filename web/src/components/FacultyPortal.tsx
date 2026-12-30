import { useCallback, useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Download, LogOut, ShieldCheck } from "lucide-react";
import { api } from "../api";
import type {
  AdvisorMessage,
  ConceptId,
  InstructorSummary,
  MasteryRow,
  QuizAttempt,
  TraceEntry,
} from "../types";
import { AcademyHero3D } from "./AcademyHero3D";
import { KnowledgeGraph3D } from "./KnowledgeGraph3D";

export function FacultyPortal() {
  const [signedIn, setSignedIn] = useState(false);
  const [username, setUsername] = useState("faculty");
  const [password, setPassword] = useState("");
  const [authErr, setAuthErr] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [tab, setTab] = useState<"overview" | "cohort" | "analytics" | "correspondence" | "system">(
    "overview"
  );
  const [summary, setSummary] = useState<InstructorSummary | null>(null);
  const [messages, setMessages] = useState<AdvisorMessage[]>([]);
  const [traces, setTraces] = useState<TraceEntry[]>([]);

  const [attDate, setAttDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [attMap, setAttMap] = useState<Record<string, "present" | "absent">>({});

  const [inspectId, setInspectId] = useState<string>("");
  const [inspectData, setInspectData] = useState<{
    mastery: MasteryRow[];
    attendance_strip: Array<{ date: string; status: string }>;
    attempts: QuizAttempt[];
  } | null>(null);

  const [newName, setNewName] = useState("");
  const [newDept, setNewDept] = useState("CSE - Year 2");
  const [newPin, setNewPin] = useState("1234");

  const loadAll = useCallback(async () => {
    const [sum, msgs, tr, att] = await Promise.all([
      api.summary(),
      api.messages(),
      api.traces(),
      api.attendanceForDay(attDate),
    ]);
    setSummary(sum);
    setMessages(msgs);
    setTraces(tr);
    setAttMap(att.statuses);
    const sid = inspectId || sum.students[0]?.ID;
    if (sid) {
      setInspectId(sid);
      setInspectData(await api.inspectStudent(sid));
    }
  }, [attDate, inspectId]);

  useEffect(() => {
    if (signedIn) loadAll().catch(() => {});
  }, [signedIn, attDate]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthErr(null);
    try {
      await api.instructorLogin(username.trim(), password);
      setSignedIn(true);
    } catch (err) {
      setAuthErr(err instanceof Error ? err.message : "Invalid credentials.");
    }
  };

  if (!signedIn || !summary) {
    return (
      <section className="relative mx-auto flex min-h-[75vh] max-w-5xl items-center justify-center overflow-hidden px-6 py-14">
        <AcademyHero3D className="absolute inset-0 opacity-75" />
        <div className="academy-card-gold relative z-10 w-full max-w-md p-8 shadow-2xl">
          <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-[#C9A24B]">
            Faculty Office
          </p>
          <h1 className="font-display mt-1 text-3xl font-bold text-white">Instructor Sign In</h1>
          <form onSubmit={handleLogin} className="mt-6 space-y-4">
            <input
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="Username"
              className="w-full rounded-xl border border-slate-700 bg-[#0B1120] px-4 py-3 text-sm text-white outline-none focus:border-[#C9A24B]"
            />
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Password"
              className="w-full rounded-xl border border-slate-700 bg-[#0B1120] px-4 py-3 text-sm text-white outline-none focus:border-[#C9A24B]"
            />
            {authErr && <p className="text-xs text-rose-400">{authErr}</p>}
            <button
              type="submit"
              className="w-full rounded-xl bg-[#C9A24B] py-3 text-sm font-semibold text-[#0B1120] transition hover:bg-[#E6C982]"
            >
              Open Faculty Console
            </button>
          </form>
        </div>
      </section>
    );
  }

  return (
    <div className="mx-auto max-w-7xl space-y-8 px-6 py-8">
      <div className="flex flex-wrap items-end justify-between gap-4 border-b border-slate-800 pb-6">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-[#C9A24B]">
            Faculty Analytics
          </p>
          <h1 className="font-display mt-1 text-4xl font-bold text-white">Cohort Overview</h1>
        </div>
        <button
          type="button"
          onClick={() => setSignedIn(false)}
          className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 px-3.5 py-2 text-xs font-medium text-slate-300 hover:text-white"
        >
          <LogOut className="h-3.5 w-3.5" /> Sign Out
        </button>
      </div>

      <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: "Enrolled Scholars", value: summary.kpis.total_students },
          { label: "Open Check-Ins", value: summary.kpis.active_flags },
          { label: "14-Day Attendance", value: `${summary.kpis.avg_attendance_pct}%` },
          { label: "Avg Score Gain", value: `+${summary.kpis.avg_gain} / 5` },
        ].map((k) => (
          <div key={k.label} className="academy-card px-6 py-5">
            <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-400">
              {k.label}
            </p>
            <p className="font-display mt-2 text-3xl font-bold text-white">{k.value}</p>
          </div>
        ))}
      </div>

      <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
        {(["overview", "cohort", "analytics", "correspondence", "system"] as const).map((t) => (
          <button
            key={t}
            type="button"
            onClick={() => {
              setTab(t);
              setNotice(null);
            }}
            className={`rounded-xl px-4 py-2 text-sm font-medium capitalize transition ${
              tab === t
                ? "bg-[#C9A24B]/15 text-[#FEF3C7] ring-1 ring-[#C9A24B]/40"
                : "text-slate-400 hover:bg-slate-800/50 hover:text-white"
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      {notice && (
        <div className="rounded-xl border border-emerald-500/35 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-200">
          {notice}
        </div>
      )}

      {tab === "overview" && (
        <div className="space-y-8">
          {summary.flags.length > 0 && (
            <div className="academy-card p-6">
              <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#C9A24B]">
                Office-Hours Check-In Queue
              </p>
              <div className="mt-4 space-y-3">
                {summary.flags.map((f) => (
                  <div
                    key={f.id}
                    className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-800 bg-[#0B1120]/60 px-4 py-3"
                  >
                    <div>
                      <p className="text-sm font-semibold text-white">
                        {f.student_id} · <span className="font-mono text-xs text-[#C9A24B]">{f.reason_code}</span>
                      </p>
                      <p className="mt-0.5 text-xs text-slate-400">{f.detail}</p>
                    </div>
                    <button
                      type="button"
                      onClick={async () => {
                        await api.resolveFlag(f.id);
                        await loadAll();
                      }}
                      className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-[#C9A24B]"
                    >
                      Mark Reviewed
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="grid gap-8 lg:grid-cols-12">
            <div className="academy-card p-6 lg:col-span-7">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#C9A24B]">
                  Lecture Attendance
                </p>
                <input
                  type="date"
                  value={attDate}
                  onChange={(e) => setAttDate(e.target.value)}
                  className="rounded-lg border border-slate-700 bg-[#0B1120] px-3 py-1.5 text-xs text-white"
                />
              </div>
              <div className="mt-4 divide-y divide-slate-800">
                {summary.students.map((s) => {
                  const cur = attMap[s.ID] ?? "present";
                  return (
                    <div key={s.ID} className="flex items-center justify-between py-3">
                      <span className="text-sm text-slate-200">
                        {s.ID} · {s.Handle}
                      </span>
                      <div className="flex gap-1.5">
                        {(["present", "absent"] as const).map((st) => (
                          <button
                            key={st}
                            type="button"
                            onClick={() => setAttMap((m) => ({ ...m, [s.ID]: st }))}
                            className={`rounded-lg px-3 py-1 text-xs font-medium capitalize transition ${
                              cur === st
                                ? st === "present"
                                  ? "bg-emerald-500/20 text-emerald-300 ring-1 ring-emerald-500/40"
                                  : "bg-rose-500/20 text-rose-300 ring-1 ring-rose-500/40"
                                : "bg-slate-900 text-slate-500"
                            }`}
                          >
                            {st}
                          </button>
                        ))}
                      </div>
                    </div>
                  );
                })}
              </div>
              <button
                type="button"
                onClick={async () => {
                  const entries = summary.students.map((s) => ({
                    student_id: s.ID,
                    status: attMap[s.ID] ?? "present",
                  }));
                  const res = await api.saveAttendance(attDate, entries);
                  await loadAll();
                  setNotice(`Saved attendance for ${res.saved} scholars on ${attDate}.`);
                }}
                className="mt-5 w-full rounded-xl bg-[#C9A24B] py-2.5 text-sm font-semibold text-[#0B1120] hover:bg-[#E6C982]"
              >
                Save Lecture Attendance
              </button>
            </div>

            <div className="academy-card p-6 lg:col-span-5">
              <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#C9A24B]">
                Enroll New Scholar
              </p>
              <div className="mt-4 space-y-3">
                <input
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  placeholder="Scholar name or handle"
                  className="w-full rounded-xl border border-slate-700 bg-[#0B1120] px-4 py-2.5 text-sm text-white outline-none focus:border-[#C9A24B]"
                />
                <input
                  value={newDept}
                  onChange={(e) => setNewDept(e.target.value)}
                  placeholder="Department / year"
                  className="w-full rounded-xl border border-slate-700 bg-[#0B1120] px-4 py-2.5 text-sm text-white outline-none focus:border-[#C9A24B]"
                />
                <input
                  type="password"
                  value={newPin}
                  onChange={(e) => setNewPin(e.target.value)}
                  placeholder="Initial passcode (4+ chars)"
                  className="w-full rounded-xl border border-slate-700 bg-[#0B1120] px-4 py-2.5 text-sm text-white outline-none focus:border-[#C9A24B]"
                />
                <button
                  type="button"
                  onClick={async () => {
                    if (!newName.trim() || newPin.trim().length < 4) return;
                    await api.addStudent({
                      nickname: newName.trim(),
                      department: newDept.trim(),
                      lang: "en",
                      pin: newPin.trim(),
                      peer_mentor: false,
                    });
                    setNewName("");
                    await loadAll();
                    setNotice("Scholar enrolled.");
                  }}
                  className="w-full rounded-xl border border-[#C9A24B]/50 py-2.5 text-sm font-medium text-[#E6C982] hover:bg-[#C9A24B]/10"
                >
                  Enroll Scholar
                </button>
              </div>
              <div className="mt-6 flex flex-wrap gap-2 border-t border-slate-800 pt-4">
                <a
                  href="/api/materials/csv/cohort"
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-slate-300 hover:border-[#C9A24B]"
                >
                  <Download className="h-3.5 w-3.5" /> Cohort CSV
                </a>
                <a
                  href="/api/materials/booklet?lang=en"
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-slate-300 hover:border-[#C9A24B]"
                >
                  <Download className="h-3.5 w-3.5" /> Revision Booklet
                </a>
              </div>
            </div>
          </div>
        </div>
      )}

      {tab === "cohort" && inspectData && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <select
              value={inspectId}
              onChange={async (e) => {
                const sid = e.target.value;
                setInspectId(sid);
                setInspectData(await api.inspectStudent(sid));
              }}
              className="rounded-xl border border-slate-700 bg-[#11192D] px-4 py-2.5 text-sm text-white"
            >
              {summary.students.map((s) => (
                <option key={s.ID} value={s.ID}>
                  {s.ID} · {s.Handle} ({s.Dept})
                </option>
              ))}
            </select>
            <button
              type="button"
              onClick={async () => {
                await api.createMessage(inspectId, "functions", "en", "office-hours review");
                await loadAll();
                setNotice("Draft created in Correspondence tab.");
              }}
              className="rounded-xl border border-[#C9A24B]/50 px-4 py-2 text-xs font-medium text-[#E6C982] hover:bg-[#C9A24B]/10"
            >
              Draft Check-In Letter
            </button>
          </div>

          <KnowledgeGraph3D mastery={inspectData.mastery} height={320} />

          <div className="academy-card p-6">
            <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#C9A24B]">
              14-Day Attendance Record
            </p>
            <div className="mt-4 flex flex-wrap gap-2">
              {inspectData.attendance_strip.map((d) => (
                <div
                  key={d.date}
                  title={`${d.date}: ${d.status}`}
                  className={`flex h-8 w-8 items-center justify-center rounded-lg font-mono text-xs font-semibold ${
                    d.status === "present"
                      ? "bg-emerald-500/20 text-emerald-300 ring-1 ring-emerald-500/40"
                      : d.status === "absent"
                      ? "bg-rose-500/20 text-rose-300 ring-1 ring-rose-500/40"
                      : "bg-slate-800 text-slate-500"
                  }`}
                >
                  {d.date.slice(-2)}
                </div>
              ))}
            </div>

            {inspectData.mastery.some((m) => m.flagged_for_faculty === 1) && (
              <div className="mt-5 flex flex-wrap gap-2">
                {inspectData.mastery
                  .filter((m) => m.flagged_for_faculty === 1)
                  .map((m) => (
                    <button
                      key={m.concept_id}
                      type="button"
                      onClick={async () => {
                        await api.unlockRetry(inspectId, m.concept_id as ConceptId);
                        await loadAll();
                        setNotice(`Unlocked retry window on ${m.concept_id}.`);
                      }}
                      className="rounded-xl bg-[#C9A24B] px-4 py-2 text-xs font-semibold text-[#0B1120]"
                    >
                      Unlock Retry: {m.concept_id}
                    </button>
                  ))}
              </div>
            )}
          </div>
        </div>
      )}

      {tab === "analytics" && (
        <div className="grid gap-8 lg:grid-cols-2">
          <div className="academy-card p-6">
            <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#C9A24B]">
              Average Score by Module (/5)
            </p>
            <div className="mt-4 h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={summary.concepts}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                  <XAxis dataKey="Concept" tick={{ fill: "#CBD5E1", fontSize: 12 }} />
                  <YAxis domain={[0, 5]} tick={{ fill: "#94A3B8", fontSize: 11 }} />
                  <Tooltip
                    contentStyle={{ backgroundColor: "#0B1120", borderColor: "#334155", color: "#fff" }}
                  />
                  <Bar dataKey="Avg Score (/5)" fill="#C9A24B" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="academy-card p-6">
            <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#C9A24B]">
              Frequent Misconceptions
            </p>
            <div className="mt-4 h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={summary.misconceptions} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                  <XAxis type="number" tick={{ fill: "#94A3B8", fontSize: 11 }} />
                  <YAxis
                    type="category"
                    dataKey="Misconception Code"
                    width={165}
                    tick={{ fill: "#CBD5E1", fontSize: 10.5 }}
                  />
                  <Tooltip
                    contentStyle={{ backgroundColor: "#0B1120", borderColor: "#334155", color: "#fff" }}
                  />
                  <Bar dataKey="Occurrences" fill="#F43F5E" radius={[0, 6, 6, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {tab === "correspondence" && (
        <div className="space-y-4">
          {messages.map((m) => (
            <div key={m.id} className="academy-card p-6">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-sm font-semibold text-white">
                  {m.student_id} · {m.subject}
                </p>
                <span
                  className={`rounded-full px-3 py-0.5 text-xs font-medium ${
                    m.approved
                      ? "bg-emerald-500/15 text-emerald-300"
                      : "bg-[#C9A24B]/15 text-[#E6C982]"
                  }`}
                >
                  {m.approved ? "Approved" : "Draft"}
                </span>
              </div>
              <p className="mt-3 text-sm leading-relaxed text-slate-300">{m.body}</p>
              {!m.approved && (
                <button
                  type="button"
                  onClick={async () => {
                    await api.approveMessage(m.id);
                    await loadAll();
                  }}
                  className="mt-4 rounded-lg border border-[#C9A24B]/50 px-3.5 py-1.5 text-xs font-medium text-[#E6C982] hover:bg-[#C9A24B]/10"
                >
                  Approve Letter
                </button>
              )}
            </div>
          ))}
        </div>
      )}

      {tab === "system" && (
        <div className="space-y-6">
          <div className="flex flex-wrap gap-3">
            <button
              type="button"
              onClick={async () => {
                const res = await api.checkModel();
                setNotice(`${res.message} (${res.model})`);
              }}
              className="rounded-xl border border-slate-700 px-4 py-2 text-xs font-medium text-slate-200 hover:border-[#C9A24B]"
            >
              Verify Model Connection
            </button>
            <button
              type="button"
              onClick={async () => {
                const res = await api.checkRule();
                await loadAll();
                setNotice(`Guardrail verified — redirected invalid loop to ${res.enforced_agent}.`);
              }}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#C9A24B] px-4 py-2 text-xs font-semibold text-[#0B1120]"
            >
              <ShieldCheck className="h-4 w-4" /> Test Rule Override
            </button>
          </div>
          <div className="space-y-2.5">
            {traces.map((t, i) => (
              <div
                key={i}
                className={`rounded-xl border p-4 text-xs ${
                  t.rejected_original
                    ? "border-amber-500/40 bg-amber-500/10"
                    : "border-slate-800 bg-[#11192D]/80"
                }`}
              >
                <div className="flex items-center justify-between font-medium text-white">
                  <span>
                    {i + 1}. {t.agent_name} · {t.target_concept ?? "general"}
                  </span>
                  <span className="font-mono text-slate-400">
                    {t.mode} · {t.latency_ms}ms
                  </span>
                </div>
                <p className="mt-1 text-slate-300">{t.reason}</p>
                {t.rejected_original && (
                  <p className="mt-1 text-amber-300">Override: {t.rejected_original}</p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
