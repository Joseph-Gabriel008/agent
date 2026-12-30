import type {
  AdvisorMessage,
  CodeTraceSpec,
  ConceptId,
  CycleResponse,
  InstructorSummary,
  LangCode,
  LessonData,
  MasteryRow,
  QuizAttempt,
  QuizQuestion,
  QuizSubmitResponse,
  SampleAccount,
  StudentDashboard,
  StudentProfile,
  TraceEntry,
  WalkthroughPayload,
} from "./types";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  const text = await res.text();
  const data = text ? JSON.parse(text) : {};
  if (!res.ok) {
    throw new Error(data?.detail ?? `Request failed (${res.status})`);
  }
  return data as T;
}

export const api = {
  status: () =>
    req<{ api_configured: boolean; offline_default: boolean; model_name: string; concepts: ConceptId[] }>(
      "/api/status"
    ),

  sampleAccounts: () => req<SampleAccount[]>("/api/sample-accounts"),
  walkthrough: () => req<WalkthroughPayload>("/api/walkthrough"),

  studentLogin: (handle: string, pin: string) =>
    req<{ student: StudentProfile }>("/api/auth/student", {
      method: "POST",
      body: JSON.stringify({ handle, pin }),
    }),

  instructorLogin: (username: string, password: string) =>
    req<{ instructor: { id: number; username: string } }>("/api/auth/instructor", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),

  dashboard: (studentId: string) => req<StudentDashboard>(`/api/student/${studentId}/dashboard`),

  setLanguage: (studentId: string, lang: LangCode) =>
    req(`/api/student/${studentId}/language`, {
      method: "POST",
      body: JSON.stringify({ lang }),
    }),

  lesson: (concept: ConceptId, lang: LangCode, strategy: string) =>
    req<{ lesson: LessonData; trace: CodeTraceSpec }>(
      `/api/lesson/${concept}?lang=${lang}&strategy=${strategy}`
    ),

  runCycle: (studentId: string, concept: ConceptId, lang: LangCode, offline: boolean) =>
    req<CycleResponse>(`/api/student/${studentId}/cycle`, {
      method: "POST",
      body: JSON.stringify({ concept, lang, offline }),
    }),

  startQuiz: (studentId: string, concept: ConceptId, mode: "full" | "drill") =>
    req<{ concept: ConceptId; mode: string; questions: QuizQuestion[] }>(
      `/api/student/${studentId}/quiz/start`,
      {
        method: "POST",
        body: JSON.stringify({ concept, mode }),
      }
    ),

  submitQuiz: (
    studentId: string,
    payload: {
      concept: ConceptId;
      mode: "full" | "drill";
      question_ids: string[];
      answers: Record<string, string>;
      lang: LangCode;
      offline: boolean;
    }
  ) =>
    req<QuizSubmitResponse>(`/api/student/${studentId}/quiz/submit`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  endTurn: (studentId: string) =>
    req("/api/queue/end", {
      method: "POST",
      body: JSON.stringify({ student_id: studentId }),
    }),

  // Instructor
  summary: () => req<InstructorSummary>("/api/instructor/summary"),
  resolveFlag: (flagId: number) =>
    req(`/api/instructor/flags/${flagId}/resolve`, { method: "POST" }),

  attendanceForDay: (day: string) =>
    req<{ day: string; statuses: Record<string, "present" | "absent"> }>(
      `/api/instructor/attendance?day=${day}`
    ),

  saveAttendance: (day: string, entries: Array<{ student_id: string; status: string }>) =>
    req<{ saved: number; day: string }>("/api/instructor/attendance/bulk", {
      method: "POST",
      body: JSON.stringify({ day, entries }),
    }),

  addStudent: (payload: {
    nickname: string;
    department: string;
    lang: LangCode;
    pin: string;
    peer_mentor: boolean;
  }) =>
    req("/api/instructor/students", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  inspectStudent: (studentId: string) =>
    req<{
      student: StudentProfile;
      mastery: MasteryRow[];
      attendance_strip: Array<{ date: string; status: string }>;
      attempts: QuizAttempt[];
    }>(`/api/instructor/students/${studentId}`),

  unlockRetry: (studentId: string, concept: ConceptId) =>
    req(`/api/instructor/students/${studentId}/unlock/${concept}`, { method: "POST" }),

  messages: () => req<AdvisorMessage[]>("/api/instructor/messages"),
  createMessage: (student_id: string, concept: ConceptId, lang: LangCode, note: string) =>
    req("/api/instructor/messages", {
      method: "POST",
      body: JSON.stringify({ student_id, concept, lang, note }),
    }),
  approveMessage: (id: number) =>
    req(`/api/instructor/messages/${id}/approve`, { method: "POST" }),

  traces: () => req<TraceEntry[]>("/api/instructor/traces"),
  checkModel: () => req<{ ok: boolean; mode: string; model: string; message: string }>("/api/instructor/system/check-model", { method: "POST" }),
  checkRule: () => req<{ enforced_agent: string; rejected: string }>("/api/instructor/system/check-rule", { method: "POST" }),
};
