import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Link, useNavigate } from "react-router-dom";
import { isAxiosError } from "axios";

import { AuthLayout } from "../layouts/AuthLayout";
import { registerStudent } from "../api/auth";

const schema = z
  .object({
    full_name: z.string().min(2, "Enter your full name"),
    email: z.string().email("Enter a valid email address"),
    password: z.string().min(8, "Password must be at least 8 characters"),
    confirmPassword: z.string(),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: "Passwords do not match",
    path: ["confirmPassword"],
  });

type FormValues = z.infer<typeof schema>;

export function RegisterPage() {
  const navigate = useNavigate();
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({ resolver: zodResolver(schema) });

  const onSubmit = async (values: FormValues) => {
    setServerError(null);
    try {
      await registerStudent({
        email: values.email,
        password: values.password,
        full_name: values.full_name,
      });
      navigate("/login", { state: { registered: true } });
    } catch (err) {
      if (isAxiosError(err) && err.response?.status === 409) {
        setServerError("An account with this email already exists.");
      } else {
        setServerError("Registration failed. Please check your details and try again.");
      }
    }
  };

  return (
    <AuthLayout title="Create your account" subtitle="Student registration for ExamSphere.">
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
        <div>
          <label htmlFor="full_name" className="block text-xs font-medium text-mist-200 mb-1.5">
            Full name
          </label>
          <input
            id="full_name"
            type="text"
            autoComplete="name"
            className="w-full rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-mist-50 focus:outline-none focus:ring-2 focus:ring-signal-500"
            {...register("full_name")}
          />
          {errors.full_name && <p className="mt-1 text-xs text-alert-500">{errors.full_name.message}</p>}
        </div>

        <div>
          <label htmlFor="email" className="block text-xs font-medium text-mist-200 mb-1.5">
            Email
          </label>
          <input
            id="email"
            type="email"
            autoComplete="email"
            className="w-full rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-mist-50 focus:outline-none focus:ring-2 focus:ring-signal-500"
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
            autoComplete="new-password"
            className="w-full rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-mist-50 focus:outline-none focus:ring-2 focus:ring-signal-500"
            {...register("password")}
          />
          {errors.password && <p className="mt-1 text-xs text-alert-500">{errors.password.message}</p>}
        </div>

        <div>
          <label htmlFor="confirmPassword" className="block text-xs font-medium text-mist-200 mb-1.5">
            Confirm password
          </label>
          <input
            id="confirmPassword"
            type="password"
            autoComplete="new-password"
            className="w-full rounded-sm border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-mist-50 focus:outline-none focus:ring-2 focus:ring-signal-500"
            {...register("confirmPassword")}
          />
          {errors.confirmPassword && (
            <p className="mt-1 text-xs text-alert-500">{errors.confirmPassword.message}</p>
          )}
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
          {isSubmitting ? "Creating account…" : "Create account"}
        </button>
      </form>

      <p className="mt-6 text-sm text-mist-400">
        Already have an account?{" "}
        <Link to="/login" className="text-signal-400 hover:text-signal-300">
          Sign in
        </Link>
      </p>
    </AuthLayout>
  );
}
