import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { isAxiosError } from "axios";

import { listExams, startExam } from "../api/exams";
import type { ExamListItem } from "../types/exam";

function formatWindow(exam: ExamListItem): string {
  const start = new Date(exam.start_time);
  const end = new Date(exam.end_time);
  return `${start.toLocaleString()} → ${end.toLocaleString()}`;
}

export function MyExamsPage() {
  const navigate = useNavigate();
  const [exams, setExams] = useState<ExamListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [startingId, setStartingId] = useState<string | null>(null);

  useEffect(() => {
    listExams()
      .then(setExams)
      .catch(() => setError("Could not load exams."))
      .finally(() => setLoading(false));
  }, []);

  const handleStart = async (examId: string) => {
    setError(null);
    setStartingId(examId);
    try {
      const state = await startExam(examId);
      navigate(`/exam/${state.session_id}`);
    } catch (err) {
      if (isAxiosError(err) && err.response?.data?.detail) {
        setError(typeof err.response.data.detail === "string" ? err.response.data.detail : "Could not start this exam.");
      } else {
        setError("Could not start this exam.");
      }
    } finally {
      setStartingId(null);
    }
  };

  return (
    <div className="min-h-screen bg-ink-950 text-mist-50">
      <header className="flex items-center justify-between border-b border-ink-700 px-8 py-4">
        <div className="flex items-center gap-2 font-display text-lg font-semibold">
          <span className="inline-block h-2 w-2 rounded-full bg-signal-500" />
          ExamSphere
        </div>
        <nav className="flex gap-4 text-sm text-mist-300">
          <Link to="/dashboard" className="hover:text-mist-50">
            Dashboard
          </Link>
          <Link to="/exams" className="text-signal-400">
            My Exams
          </Link>
        </nav>
      </header>

      <main className="mx-auto max-w-3xl px-8 py-10">
        <h1 className="font-display text-2xl font-semibold mb-1">My exams</h1>
        <p className="text-sm text-mist-400 mb-8">Exams available to you, in order of start time.</p>

        {error && (
          <p role="alert" className="mb-4 text-xs text-alert-500 bg-alert-500/10 border border-alert-500/30 rounded-sm px-3 py-2">
            {error}
          </p>
        )}

        {loading ? (
          <p className="text-sm text-mist-400">Loading…</p>
        ) : exams.length === 0 ? (
          <p className="text-sm text-mist-400">No exams are available to you right now.</p>
        ) : (
          <div className="divide-y divide-ink-700 border border-ink-700 rounded-sm bg-ink-900">
            {exams.map((exam) => (
              <div key={exam.id} className="flex items-center justify-between px-4 py-4">
                <div>
                  <p className="text-sm text-mist-50">{exam.title}</p>
                  <p className="text-xs text-mist-400 font-mono">{formatWindow(exam)}</p>
                  <p className="text-xs text-mist-400 mt-0.5">
                    {exam.duration_minutes} min · {exam.total_marks} marks
                  </p>
                </div>
                <button
                  onClick={() => handleStart(exam.id)}
                  disabled={startingId === exam.id}
                  className="rounded-sm bg-signal-500 px-4 py-2 text-sm font-medium text-white hover:bg-signal-400 disabled:opacity-60"
                >
                  {startingId === exam.id ? "Starting…" : "Start / Resume"}
                </button>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
