import { FormEvent, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { isAxiosError } from "axios";

import { createQuestion, listQuestions } from "../api/questions";
import type { QuestionDifficulty, QuestionListItem } from "../types/exam";

interface OptionDraft {
  option_text: string;
  is_correct: boolean;
}

const emptyOptions = (): OptionDraft[] => [
  { option_text: "", is_correct: false },
  { option_text: "", is_correct: false },
];

export function QuestionBankPage() {
  const [questions, setQuestions] = useState<QuestionListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [subject, setSubject] = useState("");
  const [topic, setTopic] = useState("");
  const [marks, setMarks] = useState(1);
  const [difficulty, setDifficulty] = useState<QuestionDifficulty>("MEDIUM");
  const [options, setOptions] = useState<OptionDraft[]>(emptyOptions());
  const [submitting, setSubmitting] = useState(false);

  const loadQuestions = async () => {
    setLoading(true);
    try {
      const data = await listQuestions();
      setQuestions(data);
    } catch {
      setError("Could not load the question bank.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadQuestions();
  }, []);

  const updateOption = (index: number, field: keyof OptionDraft, value: string | boolean) => {
    setOptions((prev) => prev.map((o, i) => (i === index ? { ...o, [field]: value } : o)));
  };

  const addOption = () => setOptions((prev) => [...prev, { option_text: "", is_correct: false }]);

  const removeOption = (index: number) => setOptions((prev) => prev.filter((_, i) => i !== index));

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    setSubmitting(true);
    try {
      await createQuestion({
        type: "MCQ",
        title,
        description,
        marks,
        difficulty,
        subject,
        topic,
        options,
      });
      setSuccess("Question added to the bank.");
      setTitle("");
      setDescription("");
      setSubject("");
      setTopic("");
      setMarks(1);
      setOptions(emptyOptions());
      loadQuestions();
    } catch (err) {
      if (isAxiosError(err) && err.response?.data?.detail) {
        const detail = err.response.data.detail;
        setError(typeof detail === "string" ? detail : "Please check the form for errors.");
      } else {
        setError("Failed to create the question.");
      }
    } finally {
      setSubmitting(false);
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
          <Link to="/examiner/questions" className="text-signal-400">
            Question Bank
          </Link>
          <Link to="/examiner/exams/new" className="hover:text-mist-50">
            Create Exam
          </Link>
        </nav>
      </header>

      <main className="mx-auto max-w-4xl px-8 py-10 space-y-10">
        <div>
          <h1 className="font-display text-2xl font-semibold">Question Bank</h1>
          <p className="mt-1 text-sm text-mist-400">Create MCQ questions to use across exams.</p>
        </div>

        <form onSubmit={handleSubmit} className="rounded-sm border border-ink-700 bg-ink-900 p-6 space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div className="col-span-2">
              <label className="block text-xs font-medium text-mist-200 mb-1.5">Title</label>
              <input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                required
                minLength={3}
                className="w-full rounded-sm border border-ink-600 bg-ink-950 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-signal-500"
              />
            </div>
            <div className="col-span-2">
              <label className="block text-xs font-medium text-mist-200 mb-1.5">Description / prompt</label>
              <textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                required
                rows={3}
                className="w-full rounded-sm border border-ink-600 bg-ink-950 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-signal-500"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-mist-200 mb-1.5">Subject</label>
              <input
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                required
                className="w-full rounded-sm border border-ink-600 bg-ink-950 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-signal-500"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-mist-200 mb-1.5">Topic</label>
              <input
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                required
                className="w-full rounded-sm border border-ink-600 bg-ink-950 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-signal-500"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-mist-200 mb-1.5">Marks</label>
              <input
                type="number"
                min={1}
                value={marks}
                onChange={(e) => setMarks(Number(e.target.value))}
                className="w-full rounded-sm border border-ink-600 bg-ink-950 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-signal-500"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-mist-200 mb-1.5">Difficulty</label>
              <select
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value as QuestionDifficulty)}
                className="w-full rounded-sm border border-ink-600 bg-ink-950 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-signal-500"
              >
                <option value="EASY">Easy</option>
                <option value="MEDIUM">Medium</option>
                <option value="HARD">Hard</option>
              </select>
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="block text-xs font-medium text-mist-200">
                Options (mark at least one correct)
              </label>
              <button
                type="button"
                onClick={addOption}
                className="text-xs text-signal-400 hover:text-signal-300"
              >
                + Add option
              </button>
            </div>
            <div className="space-y-2">
              {options.map((opt, i) => (
                <div key={i} className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    checked={opt.is_correct}
                    onChange={(e) => updateOption(i, "is_correct", e.target.checked)}
                    className="h-4 w-4 accent-signal-500"
                  />
                  <input
                    value={opt.option_text}
                    onChange={(e) => updateOption(i, "option_text", e.target.value)}
                    placeholder={`Option ${i + 1}`}
                    required
                    className="flex-1 rounded-sm border border-ink-600 bg-ink-950 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-signal-500"
                  />
                  {options.length > 2 && (
                    <button
                      type="button"
                      onClick={() => removeOption(i)}
                      className="text-xs text-alert-500 hover:opacity-80"
                    >
                      Remove
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>

          {error && (
            <p role="alert" className="text-xs text-alert-500 bg-alert-500/10 border border-alert-500/30 rounded-sm px-3 py-2">
              {error}
            </p>
          )}
          {success && (
            <p className="text-xs text-signal-300 bg-signal-500/10 border border-signal-500/30 rounded-sm px-3 py-2">
              {success}
            </p>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="rounded-sm bg-signal-500 px-4 py-2 text-sm font-medium text-white hover:bg-signal-400 disabled:opacity-60"
          >
            {submitting ? "Saving…" : "Add question"}
          </button>
        </form>

        <div>
          <h2 className="font-display text-lg font-semibold mb-3">
            Bank ({questions.length})
          </h2>
          {loading ? (
            <p className="text-sm text-mist-400">Loading…</p>
          ) : questions.length === 0 ? (
            <p className="text-sm text-mist-400">No questions yet — add your first one above.</p>
          ) : (
            <div className="divide-y divide-ink-700 border border-ink-700 rounded-sm bg-ink-900">
              {questions.map((q) => (
                <div key={q.id} className="flex items-center justify-between px-4 py-3 text-sm">
                  <div>
                    <p className="text-mist-50">{q.title}</p>
                    <p className="text-xs text-mist-400 font-mono">
                      {q.subject} · {q.topic} · {q.difficulty} · {q.marks} marks
                    </p>
                  </div>
                  <span className="text-xs text-mist-400">{q.type}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
