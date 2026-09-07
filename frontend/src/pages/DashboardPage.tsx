import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { fetchCurrentUser } from "../api/auth";
import { useAuthStore } from "../store/authStore";
import type { User } from "../types/auth";

export function DashboardPage() {
  const navigate = useNavigate();
  const logout = useAuthStore((s) => s.logout);
  const storedUser = useAuthStore((s) => s.user);
  const [user, setUser] = useState<User | null>(storedUser);
  const setUserInStore = useAuthStore((s) => s.setUser);

  useEffect(() => {
    if (!user) {
      fetchCurrentUser()
        .then((u) => {
          setUser(u);
          setUserInStore(u);
        })
        .catch(() => navigate("/login"));
    }
  }, [user, navigate, setUserInStore]);

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  const isExaminerOrAdmin = user?.role === "EXAMINER" || user?.role === "ADMIN";
  const isStudent = user?.role === "STUDENT";

  return (
    <div className="min-h-screen bg-ink-950 text-mist-50">
      <header className="flex items-center justify-between border-b border-ink-700 px-8 py-4">
        <div className="flex items-center gap-2 font-display text-lg font-semibold">
          <span className="inline-block h-2 w-2 rounded-full bg-signal-500" />
          ExamSphere
        </div>
        <nav className="flex items-center gap-4 text-sm text-mist-300">
          {isExaminerOrAdmin && (
            <>
              <a href="/examiner/questions" className="hover:text-mist-50">
                Question Bank
              </a>
              <a href="/examiner/exams/new" className="hover:text-mist-50">
                Create Exam
              </a>
            </>
          )}
          {isStudent && (
            <a href="/exams" className="hover:text-mist-50">
              My Exams
            </a>
          )}
          <button
            onClick={handleLogout}
            className="rounded-sm border border-ink-600 px-3 py-1.5 text-xs text-mist-200 hover:bg-ink-800"
          >
            Log out
          </button>
        </nav>
      </header>

      <main className="px-8 py-10">
        <h1 className="font-display text-2xl font-semibold">
          Welcome{user ? `, ${user.full_name}` : ""}
        </h1>
        {user && (
          <p className="mt-1 text-sm text-mist-400 font-mono">
            {user.email} · role: {user.role}
          </p>
        )}

        <div className="mt-8 grid gap-4 max-w-xl">
          {isExaminerOrAdmin && (
            <a
              href="/examiner/exams/new"
              className="rounded-sm border border-ink-700 bg-ink-900 p-6 hover:border-signal-500 transition"
            >
              <p className="font-display text-base font-semibold">Create an exam</p>
              <p className="mt-1 text-sm text-mist-400">
                Set up a new exam, add questions from the bank, and publish it.
              </p>
            </a>
          )}
          {isStudent && (
            <a
              href="/exams"
              className="rounded-sm border border-ink-700 bg-ink-900 p-6 hover:border-signal-500 transition"
            >
              <p className="font-display text-base font-semibold">My exams</p>
              <p className="mt-1 text-sm text-mist-400">
                View available exams and start or resume an attempt.
              </p>
            </a>
          )}
        </div>
      </main>
    </div>
  );
}
