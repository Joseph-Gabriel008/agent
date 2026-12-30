import { useEffect, useState } from "react";
import { GraduationCap } from "lucide-react";
import { api } from "./api";
import { FacultyPortal } from "./components/FacultyPortal";
import { StudentPortal } from "./components/StudentPortal";
import { WalkthroughView } from "./components/WalkthroughView";

export function App() {
  const [view, setView] = useState<"student" | "faculty" | "walkthrough">("student");
  const [offline, setOffline] = useState(true);
  const [modelName, setModelName] = useState("");

  useEffect(() => {
    api
      .status()
      .then((s) => {
        setOffline(!s.api_configured);
        setModelName(s.model_name);
      })
      .catch(() => {});
  }, []);

  return (
    <div className="min-h-screen bg-[#0B1120] text-[#F1F5F9]">
      {/* Calm, spacious Academy top navigation bar */}
      <header className="sticky top-0 z-40 border-b border-slate-800/80 bg-[#0B1120]/85 backdrop-blur-xl">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl border border-[#C9A24B]/40 bg-[#C9A24B]/12 text-[#E6C982]">
              <GraduationCap className="h-5 w-5" />
            </div>
            <div>
              <span className="font-display text-xl font-bold tracking-wide text-white">
                GapFinder Academy
              </span>
            </div>
          </div>

          <nav className="flex items-center gap-1 rounded-xl border border-slate-800 bg-[#11192D]/80 p-1">
            {(
              [
                ["student", "Scholars"],
                ["faculty", "Faculty"],
                ["walkthrough", "Walkthrough"],
              ] as const
            ).map(([id, label]) => (
              <button
                key={id}
                type="button"
                onClick={() => setView(id)}
                className={`rounded-lg px-4 py-1.5 text-xs font-medium transition ${
                  view === id
                    ? "bg-[#C9A24B] text-[#0B1120]"
                    : "text-slate-300 hover:text-white"
                }`}
              >
                {label}
              </button>
            ))}
          </nav>

          <button
            type="button"
            onClick={() => setOffline((o) => !o)}
            className="inline-flex items-center gap-2 rounded-full border border-slate-800 bg-[#11192D]/80 px-3.5 py-1.5 text-xs text-slate-300 transition hover:border-slate-600"
            title={modelName ? `Model: ${modelName}` : "Toggle offline mode"}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                offline ? "bg-amber-400" : "bg-emerald-400"
              }`}
            />
            {offline ? "Local Mode" : "Live"}
          </button>
        </div>
      </header>

      <main className="pb-16">
        {view === "student" && <StudentPortal offline={offline} />}
        {view === "faculty" && <FacultyPortal />}
        {view === "walkthrough" && <WalkthroughView />}
      </main>
    </div>
  );
}

export default App;
