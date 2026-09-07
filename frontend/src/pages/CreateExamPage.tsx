import { FormEvent, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { isAxiosError } from "axios";

import { addQuestionToExam, createExam, publishExam } from "../api/exams";
import { listQuestions } from "../api/questions";
import type { Exam, QuestionListItem } from "../types/exam";

export function CreateExamPage() {
  const navigate = useNavigate();
  const [step, setStep] = useState<"details" | "questions">("details");
  const [exam, setExam] = useState<Exam | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [title, setTitle] = useState("");
  const [durationMinutes, setDurationMinutes] = useState(60);
  const [startTime, setStartTime] = useState("");
  const [endTime, setEndTime] = useState("");
  const [passingMarks, setPassingMarks] = useState(0);
  const [randomizeQuestions, setRandomizeQuestions] = useState(false);
  const [randomizeOptions, setRandomizeOptions] = useState(false);
  const [fullscreenRequired, setFullscreenRequired] = useState(false);
  const [tabDetectionEnabled, setTabDetectionEnabled] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  const [questions, setQuestions] = useState<QuestionListItem[]>([]);
  const [addedIds, setAddedIds] = useState<Set<string>>(new Set());

  useEffect(() => {
    if (step === "questions") {
      listQuestions().then(setQuestions).catch(() => setError("Could not load the question bank."));
    }
  }, [step]);

  const handleCreateDetails = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const created = await createExam({
        title,
        duration_minutes: durationMinutes,
        start_time: new Date(startTime).toISOString(),
        end_time: new Date(endTime).toISOString(),
        passing_marks: passingMarks,
        randomize_questions: randomizeQuestions,
        randomize_options: randomizeOptions,
        webcam_required: false,
        fullscreen_required: fullscreenRequired,
        tab_detection_enabled: tabDetectionEnabled,
      });
      setExam(created);
      setStep("questions");
    } catch (err) {
      if (isAxiosError(err) && err.response?.data?.detail) {
        setError(typeof err.response.data.detail === "string" ? err.response.data.detail : "Please check the exam details.");
      } else {
        setError("Failed to create the exam.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleAddQuestion = async (questionId: string) => {
    if (!exam) return;
    try {
      const updated = await addQuestionToExam(exam.id, questionId);
      setExam(updated);
      setAddedIds((prev) => new Set(prev).add(questionId));
    } catch {
      setError("Could not add that question — it may already be in the exam.");
    }
  };

  const handlePublish = async () => {
    if (!exam) return;
    setError(null);
    try {
      await publishExam(exam.id);
      navigate("/dashboard");
    } catch (err) {
      if (isAxiosError(err) && err.response?.data?.detail) {
        setError(typeof err.response.data.detail === "string" ? err.response.data.detail : "Could not publish this exam.");
      } else {
        setError("Could not publish this exam.");
      }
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
          <Link to="/examiner/questions" className="hover:text-mist-50">
            Question Bank
          </Link>
          <Link to="/examiner/exams/new" className="text-signal-400">
            Create Exam
          </Link>
        </nav>
      </header>

      <main className="mx-auto max-w-3xl px-8 py-10">
        <h1 className="font-display text-2xl font-semibold mb-1">Create exam</h1>
        <p className="text-sm text-mist-400 mb-8">
          Step {step === "details" ? "1" : "2"} of 2 — {step === "details" ? "exam details" : "add questions & publish"}
        </p>

        {error && (
          <p role="alert" className="mb-4 text-xs text-alert-500 bg-alert-500/10 border border-alert-500/30 rounded-sm px-3 py-2">
            {error}
          </p>
        )}

        {step === "details" && (
          <form onSubmit={handleCreateDetails} className="rounded-sm border border-ink-700 bg-ink-900 p-6 space-y-4">
            <div>
              <label className="block text-xs font-medium text-mist-200 mb-1.5">Title</label>
              <input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                required
                minLength={3}
                className="w-full rounded-sm border border-ink-600 bg-ink-950 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-signal-500"
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-medium text-mist-200 mb-1.5">Duration (minutes)</label>
                <input
                  type="number"
                  min={1}
                  value={durationMinutes}
                  onChange={(e) => setDurationMinutes(Number(e.target.value))}
                  className="w-full rounded-sm border border-ink-600 bg-ink-950 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-signal-500"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-mist-200 mb-1.5">Passing marks</label>
                <input
                  type="number"
                  min={0}
                  value={passingMarks}
                  onChange={(e) => setPassingMarks(Number(e.target.value))}
                  className="w-full rounded-sm border border-ink-600 bg-ink-950 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-signal-500"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-mist-200 mb-1.5">Start time</label>
                <input
                  type="datetime-local"
                  value={startTime}
                  onChange={(e) => setStartTime(e.target.value)}
                  required
                  className="w-full rounded-sm border border-ink-600 bg-ink-950 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-signal-500"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-mist-200 mb-1.5">End time</label>
                <input
                  type="datetime-local"
                  value={endTime}
                  onChange={(e) => setEndTime(e.target.value)}
                  required
                  className="w-full rounded-sm border border-ink-600 bg-ink-950 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-signal-500"
                />
              </div>
            </div>

            <div className="space-y-2 pt-2 border-t border-ink-700">
              <label className="flex items-center gap-2 text-sm text-mist-200">
                <input type="checkbox" checked={randomizeQuestions} onChange={(e) => setRandomizeQuestions(e.target.checked)} className="accent-signal-500" />
                Randomize question order per student
              </label>
              <label className="flex items-center gap-2 text-sm text-mist-200">
                <input type="checkbox" checked={randomizeOptions} onChange={(e) => setRandomizeOptions(e.target.checked)} className="accent-signal-500" />
                Randomize MCQ option order per student
              </label>
              <label className="flex items-center gap-2 text-sm text-mist-200">
                <input type="checkbox" checked={fullscreenRequired} onChange={(e) => setFullscreenRequired(e.target.checked)} className="accent-signal-500" />
                Require fullscreen
              </label>
              <label className="flex items-center gap-2 text-sm text-mist-200">
                <input type="checkbox" checked={tabDetectionEnabled} onChange={(e) => setTabDetectionEnabled(e.target.checked)} className="accent-signal-500" />
                Enable tab-switch detection
              </label>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="rounded-sm bg-signal-500 px-4 py-2 text-sm font-medium text-white hover:bg-signal-400 disabled:opacity-60"
            >
              {submitting ? "Creating…" : "Continue to add questions"}
            </button>
          </form>
        )}

        {step === "questions" && exam && (
          <div className="space-y-6">
            <div className="rounded-sm border border-ink-700 bg-ink-900 p-4 flex items-center justify-between">
              <div>
                <p className="text-sm text-mist-50">{exam.title}</p>
                <p className="text-xs text-mist-400 font-mono">
                  {exam.question_count} question(s) · {exam.total_marks} total marks
                </p>
              </div>
              <button
                onClick={handlePublish}
                disabled={exam.question_count === 0}
                className="rounded-sm bg-signal-500 px-4 py-2 text-sm font-medium text-white hover:bg-signal-400 disabled:opacity-40"
              >
                Publish exam
              </button>
            </div>

            <div>
              <h2 className="font-display text-lg font-semibold mb-3">Add from question bank</h2>
              {questions.length === 0 ? (
                <p className="text-sm text-mist-400">
                  No questions in the bank yet.{" "}
                  <Link to="/examiner/questions" className="text-signal-400 hover:text-signal-300">
                    Create some first
                  </Link>
                  .
                </p>
              ) : (
                <div className="divide-y divide-ink-700 border border-ink-700 rounded-sm bg-ink-900">
                  {questions.map((q) => {
                    const added = addedIds.has(q.id);
                    return (
                      <div key={q.id} className="flex items-center justify-between px-4 py-3 text-sm">
                        <div>
                          <p className="text-mist-50">{q.title}</p>
                          <p className="text-xs text-mist-400 font-mono">
                            {q.subject} · {q.topic} · {q.difficulty} · {q.marks} marks
                          </p>
                        </div>
                        <button
                          onClick={() => handleAddQuestion(q.id)}
                          disabled={added}
                          className="rounded-sm border border-ink-600 px-3 py-1.5 text-xs text-mist-200 hover:bg-ink-800 disabled:opacity-40"
                        >
                          {added ? "Added" : "Add"}
                        </button>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
