import { ReactNode } from "react";

interface AuthLayoutProps {
  title: string;
  subtitle: string;
  children: ReactNode;
}

export function AuthLayout({ title, subtitle, children }: AuthLayoutProps) {
  return (
    <div className="min-h-screen w-full bg-ink-950 text-mist-50 flex">
      {/* Left: brand panel */}
      <div className="hidden lg:flex lg:w-5/12 flex-col justify-between border-r border-ink-700 px-12 py-14 bg-ink-900">
        <div>
          <div className="flex items-center gap-2 font-display text-xl font-semibold tracking-tight">
            <span className="inline-block h-2 w-2 rounded-full bg-signal-500" />
            ExamSphere
          </div>
          <p className="mt-1 text-sm text-mist-400 font-mono">
            distributed-online-examination-platform
          </p>
        </div>

        <div className="space-y-6">
          <p className="font-display text-3xl leading-tight text-mist-50">
            Server-timed. Session-audited.
            <br />
            Built for integrity at scale.
          </p>
          <ul className="space-y-2 text-sm text-mist-200 font-mono">
            <li>· Server-authoritative exam timer</li>
            <li>· Real-time autosave over WebSockets</li>
            <li>· Proctoring event logging &amp; risk scoring</li>
          </ul>
        </div>

        <p className="text-xs text-mist-400">
          Phase 1 build — authentication &amp; core schema.
        </p>
      </div>

      {/* Right: form panel */}
      <div className="flex flex-1 items-center justify-center px-6 py-14">
        <div className="w-full max-w-sm">
          <div className="mb-8 lg:hidden flex items-center gap-2 font-display text-lg font-semibold">
            <span className="inline-block h-2 w-2 rounded-full bg-signal-500" />
            ExamSphere
          </div>
          <h1 className="font-display text-2xl font-semibold text-mist-50">{title}</h1>
          <p className="mt-1 text-sm text-mist-400">{subtitle}</p>
          <div className="mt-8">{children}</div>
        </div>
      </div>
    </div>
  );
}
