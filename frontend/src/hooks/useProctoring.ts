import { useEffect, useRef, useState } from "react";
import { logProctoringEvent } from "../api/proctoring";
import type { ProctoringEventType } from "../api/proctoring";

interface ProctoringWarning {
  type: ProctoringEventType;
  message: string;
  severity: string;
}

/**
 * Wires up browser-visible proctoring signals (tab switch via the Page
 * Visibility API, fullscreen exit, window blur/focus) and reports them to
 * the server. This is the browser-side half of proctoring -- webcam-based
 * face presence/multiple-face detection is NOT implemented here; it needs a
 * client-side ML model (e.g. MediaPipe Face Detection) sampling the video
 * stream, which is a natural next addition documented as an upgrade path
 * rather than built in this MVP.
 */
export function useProctoring(sessionId: string | null, enabled: boolean, tabDetectionEnabled: boolean) {
  const [lastWarning, setLastWarning] = useState<ProctoringWarning | null>(null);
  const [riskScore, setRiskScore] = useState(0);
  const reportedRef = useRef(false);

  useEffect(() => {
    if (!sessionId || !enabled) return;

    const report = async (type: ProctoringEventType, message: string) => {
      try {
        const result = await logProctoringEvent(sessionId, type);
        setRiskScore(result.risk_score);
        setLastWarning({ type, message, severity: result.severity });
      } catch {
        // Non-fatal -- proctoring event logging failures shouldn't block the exam.
      }
    };

    const handleVisibilityChange = () => {
      if (!tabDetectionEnabled) return;
      if (document.hidden) {
        report("TAB_SWITCH", "You switched away from the exam tab. This has been recorded.");
      } else {
        report("WINDOW_FOCUS", "");
      }
    };

    const handleFullscreenChange = () => {
      if (!document.fullscreenElement) {
        report("FULLSCREEN_EXIT", "You exited fullscreen mode. This has been recorded.");
      }
    };

    const handleBlur = () => {
      report("WINDOW_BLUR", "The exam window lost focus. This has been recorded.");
    };

    document.addEventListener("visibilitychange", handleVisibilityChange);
    document.addEventListener("fullscreenchange", handleFullscreenChange);
    window.addEventListener("blur", handleBlur);

    return () => {
      document.removeEventListener("visibilitychange", handleVisibilityChange);
      document.removeEventListener("fullscreenchange", handleFullscreenChange);
      window.removeEventListener("blur", handleBlur);
    };
  }, [sessionId, enabled, tabDetectionEnabled]);

  const requestFullscreen = () => {
    if (!reportedRef.current) {
      document.documentElement.requestFullscreen?.().catch(() => {
        /* user may deny -- non-fatal */
      });
      reportedRef.current = true;
    }
  };

  return { lastWarning, riskScore, requestFullscreen };
}
