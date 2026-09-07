import { api } from "./client";

export interface TestCaseResult {
  test_case_id: string;
  is_hidden: boolean;
  passed: boolean;
  input: string | null;
  expected_output: string | null;
  actual_output: string | null;
  execution_time: number;
  timed_out: boolean;
}

export interface CodingSubmissionResult {
  id: string;
  status: "QUEUED" | "RUNNING" | "PASSED" | "FAILED" | "ERROR" | "TIMEOUT";
  score: number;
  execution_time: number | null;
  submitted_at: string;
  results: TestCaseResult[];
}

export async function submitCode(
  sessionId: string,
  questionId: string,
  language: string,
  sourceCode: string
): Promise<CodingSubmissionResult> {
  const { data } = await api.post<CodingSubmissionResult>(
    `/sessions/${sessionId}/questions/${questionId}/coding-submissions`,
    { language, source_code: sourceCode }
  );
  return data;
}
