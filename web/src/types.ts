export type ConceptId =
  | "variables"
  | "conditions"
  | "loops"
  | "functions"
  | "recursion";

export type LangCode = "en" | "tanglish";
export type ConceptStatus = "locked" | "weak" | "learning" | "mastered";

export interface StudentProfile {
  id: string;
  nickname: string;
  lang: LangCode;
  department: string;
  xp_points: number;
  peer_mentor: boolean;
}

export interface SampleAccount {
  id: string;
  nickname: string;
  department: string;
  lang: LangCode;
  pin: string;
  peer_mentor: boolean;
}

export interface MasteryRow {
  student_id: string;
  concept_id: ConceptId;
  status: ConceptStatus;
  attempts: number;
  total_failures: number;
  retries_used: number;
  baseline_score: number | null;
  best_score: number | null;
  last_score: number | null;
  flagged_for_faculty: number;
  updated_at?: string;
}

export interface QuizAttempt {
  id: number;
  student_id: string;
  concept_id: ConceptId;
  score: number;
  total: number;
  passed: number;
  misconceptions: string[];
  mode: string;
  created_at: string;
}

export interface PriorityItem {
  concept: ConceptId;
  status: ConceptStatus;
  priority_score: number;
  unlocks_count: number;
  best_score: number | null;
  top_misconceptions: string[];
  est_minutes: number;
}

export interface TraceEntry {
  agent_name: string;
  target_concept: string | null;
  reason: string;
  mode: string;
  latency_ms: number;
  rejected_original?: string | null;
  created_at?: string;
}

export interface ReadinessMetrics {
  score: number;
  tier: string;
  color: string;
  mastered: number;
  accuracy_pct: number;
  attendance_pct: number;
}

export interface StudentDashboard {
  student: StudentProfile;
  current_concept: ConceptId;
  mastery: MasteryRow[];
  attempts: QuizAttempt[];
  attendance: {
    window_days: number;
    total_marked: number;
    present_days: number;
    attendance_rate: number;
    consecutive_absences: number;
  };
  readiness: ReadinessMetrics;
  priorities: PriorityItem[];
  module_progress: Array<{ module_id: string; badge_earned: number }>;
  traces: TraceEntry[];
}

export interface LessonData {
  concept: ConceptId;
  title: string;
  explanation: string;
  code_example: string;
  takeaway: string;
  strategy: string;
  lang: LangCode;
  mode: string;
}

export interface CodeTraceStep {
  line: number;
  vars: Record<string, string>;
  stack: string[];
  out: string;
  note: string;
}

export interface CodeTraceSpec {
  title: string;
  code: string[];
  steps: CodeTraceStep[];
}

export interface CycleResponse {
  decision: { next_agent: string; target_concept: string | null; reason: string; strategy: string };
  catchup: { days_missed: number; welcome_message: string; steps: string[] } | null;
  diagnostic: { checked_concept: string; weak_prerequisite: ConceptId | null; summary: string; recommended_action: string };
  plan: { goal_concept: string; weak_prerequisite: string | null; steps: string[]; estimated_minutes: number };
  lesson: LessonData;
  trace: CodeTraceSpec;
  traces: TraceEntry[];
}

export interface QuizQuestion {
  id: string;
  concept: ConceptId;
  difficulty: string;
  prompt: string;
  code_snippet: string;
  options: Array<{ id: string; text: string }>;
  hint_en: string;
  hint_tanglish: string;
}

export interface QuizSubmitResponse {
  grade: {
    concept: ConceptId;
    score: number;
    total: number;
    passed: boolean;
    percent: number;
    missed_questions: string[];
    misconception_codes: string[];
    explanations_en: string[];
    explanations_tanglish: string[];
  };
  outcome: {
    new_status?: string;
    flag_for_faculty?: boolean;
    unlock_next?: ConceptId | null;
    trace_back_to?: ConceptId | null;
    drill?: boolean;
  };
  xp_added: number;
  total_xp: number;
}

export interface InstructorSummary {
  kpis: {
    total_students: number;
    active_flags: number;
    avg_attendance_pct: number;
    avg_gain: number;
    total_xp: number;
    total_badges: number;
  };
  students: Array<{
    ID: string;
    Handle: string;
    Dept: string;
    Lang: string;
    "Mastered (/5)": number;
    "Weak Concepts": string;
    "14d Attendance %": number;
    "Check-In Flags": string;
  }>;
  concepts: Array<{
    Concept: string;
    Quizzes: number;
    "Avg Score (/5)": number;
    "Pass Rate %": number;
    "Office-Hours Flags": number;
  }>;
  misconceptions: Array<{
    "Misconception Code": string;
    Occurrences: number;
  }>;
  progress: Array<{
    "Student ID": string;
    Concept: string;
    "Before (/5)": number;
    "Best (/5)": number;
    Gain: number;
  }>;
  flags: Array<{
    id: number;
    student_id: string;
    reason_code: string;
    detail: string;
    resolved: number;
  }>;
}

export interface AdvisorMessage {
  id: number;
  student_id: string;
  lang: LangCode;
  subject: string;
  body: string;
  approved: number;
  created_at: string;
}

export interface WalkthroughPayload {
  title: string;
  description: string;
  steps: TraceEntry[];
}
