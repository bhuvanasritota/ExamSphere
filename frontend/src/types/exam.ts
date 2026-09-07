export type QuestionType = "MCQ" | "CODING" | "SUBJECTIVE";
export type QuestionDifficulty = "EASY" | "MEDIUM" | "HARD";
export type ExamStatus = "DRAFT" | "PUBLISHED" | "ACTIVE" | "COMPLETED" | "ARCHIVED";
export type ExamSessionStatus = "NOT_STARTED" | "IN_PROGRESS" | "SUBMITTED" | "AUTO_SUBMITTED" | "TERMINATED";

export interface MCQOptionInput {
  option_text: string;
  is_correct: boolean;
}

export interface MCQOption {
  id: string;
  option_text: string;
  is_correct: boolean;
}

export interface MCQOptionPublic {
  id: string;
  option_text: string;
}

export interface Question {
  id: string;
  type: QuestionType;
  title: string;
  description: string;
  marks: number;
  difficulty: QuestionDifficulty;
  subject: string;
  topic: string;
  explanation: string | null;
  options: MCQOption[];
}

export interface QuestionListItem {
  id: string;
  type: QuestionType;
  title: string;
  marks: number;
  difficulty: QuestionDifficulty;
  subject: string;
  topic: string;
}

export interface Exam {
  id: string;
  title: string;
  description: string | null;
  instructions: string | null;
  duration_minutes: number;
  start_time: string;
  end_time: string;
  total_marks: number;
  passing_marks: number;
  status: ExamStatus;
  randomize_questions: boolean;
  randomize_options: boolean;
  webcam_required: boolean;
  fullscreen_required: boolean;
  tab_detection_enabled: boolean;
  created_by: string;
  question_count: number;
}

export interface ExamListItem {
  id: string;
  title: string;
  status: ExamStatus;
  start_time: string;
  end_time: string;
  duration_minutes: number;
  total_marks: number;
}

export interface SessionQuestion {
  question_id: string;
  order: number;
  marks: number;
  type: QuestionType;
  title: string;
  description: string;
  options: MCQOptionPublic[];
}

export interface ExistingAnswer {
  question_id: string;
  answer_text: string | null;
  selected_option: string | null;
  saved_at: string;
}

export interface ExamSessionState {
  session_id: string;
  exam_id: string;
  exam_title: string;
  status: ExamSessionStatus;
  started_at: string | null;
  expires_at: string | null;
  remaining_seconds: number;
  questions: SessionQuestion[];
  answers: ExistingAnswer[];
  webcam_required: boolean;
  fullscreen_required: boolean;
  tab_detection_enabled: boolean;
}
