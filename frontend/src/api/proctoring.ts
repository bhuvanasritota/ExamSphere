import { api } from "./client";

export type ProctoringEventType =
  | "TAB_SWITCH"
  | "FULLSCREEN_EXIT"
  | "NO_FACE"
  | "MULTIPLE_FACES"
  | "CAMERA_DISABLED"
  | "CAMERA_DISCONNECTED"
  | "WINDOW_BLUR"
  | "WINDOW_FOCUS";

export async function logProctoringEvent(
  sessionId: string,
  eventType: ProctoringEventType,
  metadata?: Record<string, unknown>
): Promise<{ severity: string; risk_score: number }> {
  const { data } = await api.post(`/sessions/${sessionId}/proctoring-events`, {
    event_type: eventType,
    event_metadata: metadata,
  });
  return data;
}
