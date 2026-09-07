import { api } from "./client";
import type { Exam, ExamListItem, ExamSessionState } from "../types/exam";

export interface CreateExamPayload {
  title: string;
  description?: string;
  instructions?: string;
  duration_minutes: number;
  start_time: string;
  end_time: string;
  passing_marks: number;
  randomize_questions: boolean;
  randomize_options: boolean;
  webcam_required: boolean;
  fullscreen_required: boolean;
  tab_detection_enabled: boolean;
}

export async function createExam(payload: CreateExamPayload): Promise<Exam> {
  const { data } = await api.post<Exam>("/exams", payload);
  return data;
}

export async function listExams(): Promise<ExamListItem[]> {
  const { data } = await api.get<ExamListItem[]>("/exams");
  return data;
}

export async function getExam(examId: string): Promise<Exam> {
  const { data } = await api.get<Exam>(`/exams/${examId}`);
  return data;
}

export async function addQuestionToExam(examId: string, questionId: string): Promise<Exam> {
  const { data } = await api.post<Exam>(`/exams/${examId}/questions`, { question_id: questionId });
  return data;
}

export async function publishExam(examId: string): Promise<Exam> {
  const { data } = await api.post<Exam>(`/exams/${examId}/publish`);
  return data;
}

export async function startExam(examId: string): Promise<ExamSessionState> {
  const { data } = await api.post<ExamSessionState>(`/exams/${examId}/start`);
  return data;
}

export async function getSessionState(sessionId: string): Promise<ExamSessionState> {
  const { data } = await api.get<ExamSessionState>(`/sessions/${sessionId}`);
  return data;
}

export async function saveAnswer(
  sessionId: string,
  questionId: string,
  payload: { answer_text?: string | null; selected_option?: string | null }
): Promise<{ question_id: string; saved_at: string; remaining_seconds: number }> {
  const { data } = await api.put(`/sessions/${sessionId}/answers/${questionId}`, payload);
  return data;
}

export async function submitSession(
  sessionId: string
): Promise<{ session_id: string; status: string; submitted_at: string }> {
  const { data } = await api.post(`/sessions/${sessionId}/submit`);
  return data;
}
