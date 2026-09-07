import { useEffect, useRef, useState } from "react";
import { useAuthStore } from "../store/authStore";

interface TimerMessage {
  type: "timer" | "session_ended";
  remaining_seconds?: number;
  status?: string;
}

function wsBaseUrl(): string {
  const apiBase = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";
  // Strip the /api/v1 suffix and swap http(s) -> ws(s) to reach the root-level /ws route.
  const httpRoot = apiBase.replace(/\/api\/v1\/?$/, "");
  return httpRoot.replace(/^http/, "ws");
}

/**
 * Connects to the server's WebSocket timer channel for a session and keeps
 * `remainingSeconds` in sync with the server-authoritative clock. Falls back
 * to local client-side countdown between ticks so the UI doesn't stall, but
 * every tick from the server overwrites any local drift.
 */
export function useExamTimer(sessionId: string | null, initialRemainingSeconds: number) {
  const accessToken = useAuthStore((s) => s.accessToken);
  const [remainingSeconds, setRemainingSeconds] = useState(initialRemainingSeconds);
  const [connectionStatus, setConnectionStatus] = useState<"connecting" | "connected" | "disconnected">(
    "connecting"
  );
  const [sessionEnded, setSessionEnded] = useState<string | null>(null);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    if (!sessionId || !accessToken) return;

    const url = `${wsBaseUrl()}/ws/sessions/${sessionId}?token=${encodeURIComponent(accessToken)}`;
    const ws = new WebSocket(url);
    wsRef.current = ws;

    ws.onopen = () => setConnectionStatus("connected");
    ws.onclose = () => setConnectionStatus("disconnected");
    ws.onerror = () => setConnectionStatus("disconnected");
    ws.onmessage = (event) => {
      const message: TimerMessage = JSON.parse(event.data);
      if (message.type === "timer" && typeof message.remaining_seconds === "number") {
        setRemainingSeconds(message.remaining_seconds);
      }
      if (message.type === "session_ended") {
        setSessionEnded(message.status ?? "ENDED");
      }
    };

    return () => {
      ws.close();
      wsRef.current = null;
    };
  }, [sessionId, accessToken]);

  // Local ticking between server ticks so the displayed number doesn't freeze.
  useEffect(() => {
    if (remainingSeconds <= 0) return;
    const interval = setInterval(() => {
      setRemainingSeconds((s) => Math.max(0, s - 1));
    }, 1000);
    return () => clearInterval(interval);
  }, [remainingSeconds > 0]);

  return { remainingSeconds, connectionStatus, sessionEnded };
}
