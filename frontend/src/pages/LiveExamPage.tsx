import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { getSessionState, saveAnswer, submitSession } from "../api/exams";
import { submitCode, type CodingSubmissionResult } from "../api/coding";
import { useDebouncedCallback } from "../hooks/useDebouncedCallback";
import { useExamTimer } from "../hooks/useExamTimer";
import { useProctoring } from "../hooks/useProctoring";
import type { ExamSessionState } from "../types/exam";

type SaveStatus = "idle" | "saving" | "saved" | "error";

function formatTime(totalSeconds: number): string {
  const h = Math.floor(totalSeconds / 3600);
  const m = Math.floor((totalSeconds % 3600) / 60);
  const s = totalSeconds % 60;
  const pad = (n: number) => n.toString().padStart(2, "0");
  return h > 0 ? `${pad(h)}:${pad(m)}:${pad(s)}` : `${pad(m)}:${pad(s)}`;
}

export function LiveExamPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const navigate = useNavigate();

  const [state, setState] = useState<ExamSessionState | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [selections, setSelections] = useState<Record<string, string>>({});
  const [codeDrafts, setCodeDrafts] = useState<Record<string, string>>({});
  const [codingResults, setCodingResults] = useState<Record<string, CodingSubmissionResult>>({});
  const [runningCode, setRunningCode] = useState(false);
  const [saveStatus, setSaveStatus] = useState<SaveStatus>("idle");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!sessionId) return;
    getSessionState(sessionId)
      .then((data) => {
        setState(data);
        const initialSelections: Record<string, string> = {};
        const initialCode: Record<string, string> = {};
        for (const a of data.answers) {
          if (a.selected_option) initialSelections[a.question_id] = a.selected_option;
          if (a.answer_text) initialCode[a.question_id] = a.answer_text;
        }
        setSelections(initialSelections);
        setCodeDrafts(initialCode);
        if (data.status !== "IN_PROGRESS") {
          navigate("/exams", { replace: true });
        }
      })
      .catch(() => setLoadError("Could not load this exam session."));
  }, [sessionId, navigate]);

  const { remainingSeconds, connectionStatus, sessionEnded } = useExamTimer(
    sessionId ?? null,
    state?.remaining_seconds ?? 0
  );

  const { lastWarning, requestFullscreen } = useProctoring(
    sessionId ?? null,
    state?.status === "IN_PROGRESS",
    state?.tab_detection_enabled ?? true
  );

  useEffect(() => {
    if (state?.fullscreen_required) {
      requestFullscreen();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [state?.fullscreen_required]);

  useEffect(() => {
    if (sessionEnded) {
      navigate("/exams", { replace: true });
    }
  }, [sessionEnded, navigate]);

  const doSave = useCallback(
    async (questionId: string, selectedOption: string) => {
      if (!sessionId) return;
      setSaveStatus("saving");
      try {
        await saveAnswer(sessionId, questionId, { selected_option: selectedOption });
        setSaveStatus("saved");
      } catch {
        setSaveStatus("error");
      }
    },
    [sessionId]
  );

  const debouncedSave = useDebouncedCallback(doSave, 500);

  const handleSelect = (questionId: string, optionId: string) => {
    setSelections((prev) => ({ ...prev, [questionId]: optionId }));
    debouncedSave(questionId, optionId);
  };

  const handleRunCode = async (questionId: string) => {
    if (!sessionId) return;
    setRunningCode(true);
    try {
      const result = await submitCode(sessionId, questionId, "python", codeDrafts[questionId] ?? "");
      setCodingResults((prev) => ({ ...prev, [questionId]: result }));
    } finally {
      setRunningCode(false);
    }
  };

  const handleSubmit = async () => {
    if (!sessionId) return;
    if (!window.confirm("Submit your exam now? You will not be able to make further changes.")) return;
    setSubmitting(true);
    try {
      await submitSession(sessionId);
      navigate("/exams", { replace: true });
    } finally {
      setSubmitting(false);
    }
  };

  const questionCount = state?.questions.length ?? 0;
  const currentQuestion = state?.questions[currentIndex];

  const answeredCount = useMemo(() => Object.keys(selections).length, [selections]);

  if (loadError) {
    return (
      <div className="min-h-screen bg-ink-950 text-mist-50 flex items-center justify-center">
        <p className="text-sm text-alert-500">{loadError}</p>
      </div>
    );
  }

  if (!state || !currentQuestion) {
    return (
      <div className="min-h-screen bg-ink-950 text-mist-50 flex items-center justify-center">
        <p className="text-sm text-mist-400">Loading exam…</p>
      </div>
    );
  }

  const urgent = remainingSeconds <= 60;

  return (
    <div className="min-h-screen bg-ink-950 text-mist-50 flex flex-col">
      {/* Top bar: exam title, timer, connection/save status */}
      <header className="flex items-center justify-between border-b border-ink-700 px-6 py-3">
        <div>
          <p className="font-display text-sm font-semibold">{state.exam_title}</p>
          <p className="text-xs text-mist-400 font-mono">
            {connectionStatus === "connected" ? "● live" : connectionStatus === "connecting" ? "○ connecting" : "○ offline"}
            {"  ·  "}
            {saveStatus === "saving" && "saving…"}
            {saveStatus === "saved" && "saved"}
            {saveStatus === "error" && <span className="text-alert-500">save failed</span>}
            {saveStatus === "idle" && "no changes"}
          </p>
        </div>
        <div
          className={`font-mono text-2xl font-semibold tabular-nums ${urgent ? "text-alert-500" : "text-mist-50"}`}
          role="timer"
          aria-live="polite"
        >
          {formatTime(remainingSeconds)}
        </div>
      </header>

      {lastWarning && lastWarning.message && (
        <div
          role="alert"
          className="border-b border-alert-500/30 bg-alert-500/10 px-6 py-2 text-xs text-alert-500"
        >
          ⚠ {lastWarning.message}
        </div>
      )}

      <div className="flex flex-1 overflow-hidden">
        {/* Question palette */}
        <aside className="w-56 border-r border-ink-700 bg-ink-900 p-4 overflow-y-auto">
          <p className="text-xs font-medium text-mist-400 mb-3">
            {answeredCount} / {questionCount} answered
          </p>
          <div className="grid grid-cols-5 gap-2">
            {state.questions.map((q, i) => {
              const answered = Boolean(selections[q.question_id]);
              const isCurrent = i === currentIndex;
              return (
                <button
                  key={q.question_id}
                  onClick={() => setCurrentIndex(i)}
                  className={[
                    "h-9 w-9 rounded-sm text-xs font-mono border",
                    isCurrent
                      ? "border-signal-400 bg-signal-500/20 text-signal-300"
                      : answered
                        ? "border-ink-600 bg-ink-800 text-mist-50"
                        : "border-ink-700 bg-ink-950 text-mist-400",
                  ].join(" ")}
                >
                  {i + 1}
                </button>
              );
            })}
          </div>
        </aside>

        {/* Answer area */}
        <main className="flex-1 overflow-y-auto px-8 py-8">
          <div className="max-w-2xl">
            <p className="text-xs text-mist-400 font-mono mb-2">
              Question {currentIndex + 1} of {questionCount} · {currentQuestion.marks} marks
            </p>
            <h1 className="font-display text-xl font-semibold mb-4">{currentQuestion.title}</h1>
            <p className="text-sm text-mist-200 mb-6 whitespace-pre-wrap">{currentQuestion.description}</p>

            {currentQuestion.type === "MCQ" && (
              <div className="space-y-2">
                {currentQuestion.options.map((opt) => {
                  const selected = selections[currentQuestion.question_id] === opt.id;
                  return (
                    <label
                      key={opt.id}
                      className={[
                        "flex items-center gap-3 rounded-sm border px-4 py-3 text-sm cursor-pointer transition",
                        selected ? "border-signal-400 bg-signal-500/10" : "border-ink-700 bg-ink-900 hover:bg-ink-800",
                      ].join(" ")}
                    >
                      <input
                        type="radio"
                        name={currentQuestion.question_id}
                        checked={selected}
                        onChange={() => handleSelect(currentQuestion.question_id, opt.id)}
                        className="accent-signal-500"
                      />
                      {opt.option_text}
                    </label>
                  );
                })}
              </div>
            )}

            {currentQuestion.type === "CODING" && (
              <div className="space-y-3">
                <p className="text-xs text-mist-400 font-mono">Language: python</p>
                <textarea
                  value={codeDrafts[currentQuestion.question_id] ?? ""}
                  onChange={(e) =>
                    setCodeDrafts((prev) => ({ ...prev, [currentQuestion.question_id]: e.target.value }))
                  }
                  spellCheck={false}
                  rows={14}
                  placeholder="# Read from stdin with input(), print your answer with print()"
                  className="w-full rounded-sm border border-ink-600 bg-ink-950 px-4 py-3 font-mono text-sm text-mist-50 focus:outline-none focus:ring-2 focus:ring-signal-500"
                />
                <button
                  onClick={() => handleRunCode(currentQuestion.question_id)}
                  disabled={runningCode}
                  className="rounded-sm border border-ink-600 px-4 py-2 text-sm text-mist-200 hover:bg-ink-800 disabled:opacity-60"
                >
                  {runningCode ? "Running…" : "Run against test cases"}
                </button>

                {codingResults[currentQuestion.question_id] && (
                  <div className="rounded-sm border border-ink-700 bg-ink-900 p-4 space-y-2">
                    <p className="text-sm">
                      Status:{" "}
                      <span
                        className={
                          codingResults[currentQuestion.question_id].status === "PASSED"
                            ? "text-signal-300"
                            : "text-alert-500"
                        }
                      >
                        {codingResults[currentQuestion.question_id].status}
                      </span>{" "}
                      · Score: {codingResults[currentQuestion.question_id].score.toFixed(0)}%
                    </p>
                    <div className="space-y-1">
                      {codingResults[currentQuestion.question_id].results.map((r, i) => (
                        <div key={r.test_case_id} className="text-xs font-mono flex items-center gap-2">
                          <span className={r.passed ? "text-signal-300" : "text-alert-500"}>
                            {r.passed ? "✓" : "✗"}
                          </span>
                          <span className="text-mist-400">
                            Test {i + 1}{r.is_hidden ? " (hidden)" : ""}
                            {r.timed_out ? " — timed out" : ""}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            <div className="mt-8 flex items-center justify-between">
              <button
                onClick={() => setCurrentIndex((i) => Math.max(0, i - 1))}
                disabled={currentIndex === 0}
                className="rounded-sm border border-ink-600 px-4 py-2 text-sm text-mist-200 hover:bg-ink-800 disabled:opacity-40"
              >
                Previous
              </button>
              {currentIndex < questionCount - 1 ? (
                <button
                  onClick={() => setCurrentIndex((i) => Math.min(questionCount - 1, i + 1))}
                  className="rounded-sm bg-signal-500 px-4 py-2 text-sm font-medium text-white hover:bg-signal-400"
                >
                  Next
                </button>
              ) : (
                <button
                  onClick={handleSubmit}
                  disabled={submitting}
                  className="rounded-sm bg-alert-500 px-4 py-2 text-sm font-medium text-white hover:opacity-90 disabled:opacity-60"
                >
                  {submitting ? "Submitting…" : "Submit exam"}
                </button>
              )}
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}
