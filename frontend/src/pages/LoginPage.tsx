import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Link, useNavigate } from "react-router-dom";
import { isAxiosError } from "axios";

import { AuthLayout } from "../layouts/AuthLayout";
import { login, fetchCurrentUser } from "../api/auth";
import { useAuthStore } from "../store/authStore";

const schema = z.object({
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(1, "Password is required"),
});

type FormValues = z.infer<typeof schema>;

export function LoginPage() {
  const navigate = useNavigate();
  const setTokens = useAuthStore((s) => s.setTokens);
  const setUser = useAuthStore((s) => s.setUser);
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({ resolver: zodResolver(schema) });

  const onSubmit = async (values: FormValues) => {
    setServerError(null);
    try {
      const tokens = await login(values);
      setTokens(tokens.access_token, tokens.refresh_token);
      const user = await fetchCurrentUser();
      setUser(user);
      navigate("/dashboard");
    } catch (err) {
      if (isAxiosError(err) && err.response?.status === 401) {
        setServerError("Incorrect email or password.");
      } else {
        setServerError("Something went wrong. Please try again.");
      }
    }
  };

  return (
    <AuthLayout title="Sign in" subtitle="Access your ExamSphere account.">
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
        <div>
          <label htmlFor="email" className="block text-xs font-medium text-mist-200 mb-1.5">
            Email
          </label>
          <input
            id="email"
            type="email"
            autoComplete="email"
            className="w-full rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-mist-50 placeholder:text-mist-400 focus:outline-none focus:ring-2 focus:ring-signal-500"
            placeholder="you@example.com"
            {...register("email")}
          />
          {errors.email && <p className="mt-1 text-xs text-alert-500">{errors.email.message}</p>}
        </div>

        <div>
          <label htmlFor="password" className="block text-xs font-medium text-mist-200 mb-1.5">
            Password
          </label>
          <input
            id="password"
            type="password"
            autoComplete="current-password"
            className="w-full rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-mist-50 focus:outline-none focus:ring-2 focus:ring-signal-500"
            {...register("password")}
          />
          {errors.password && <p className="mt-1 text-xs text-alert-500">{errors.password.message}</p>}
        </div>

        {serverError && (
          <p role="alert" className="text-xs text-alert-500 bg-alert-500/10 border border-alert-500/30 rounded-sm px-3 py-2">
            {serverError}
          </p>
        )}

        <button
          type="submit"
          disabled={isSubmitting}
          className="w-full rounded-sm bg-signal-500 py-2.5 text-sm font-medium text-white transition hover:bg-signal-400 disabled:opacity-60"
        >
          {isSubmitting ? "Signing in…" : "Sign in"}
        </button>
      </form>

      <p className="mt-6 text-sm text-mist-400">
        Don&apos;t have an account?{" "}
        <Link to="/register" className="text-signal-400 hover:text-signal-300">
          Register as a student
        </Link>
      </p>

      <div className="mt-8 rounded-sm border border-ink-700 bg-ink-900 px-4 py-3 text-xs text-mist-400 font-mono">
        Demo: student@examsphere.dev / Student@12345
      </div>
    </AuthLayout>
  );
}
