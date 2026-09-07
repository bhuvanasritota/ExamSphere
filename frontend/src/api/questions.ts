import { api } from "./client";
import type { MCQOptionInput, Question, QuestionDifficulty, QuestionListItem, QuestionType } from "../types/exam";

export interface CreateQuestionPayload {
  type: QuestionType;
  title: string;
  description: string;
  marks: number;
  difficulty: QuestionDifficulty;
  subject: string;
  topic: string;
  explanation?: string;
  options?: MCQOptionInput[];
}

export async function createQuestion(payload: CreateQuestionPayload): Promise<Question> {
  const { data } = await api.post<Question>("/questions", payload);
  return data;
}

export async function listQuestions(): Promise<QuestionListItem[]> {
  const { data } = await api.get<QuestionListItem[]>("/questions");
  return data;
}
