import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import ExamSessionStatus, QuestionType
from app.schemas.question import MCQOptionPublic


class SessionQuestionPublic(BaseModel):
    """A question as shown to the student taking the exam — never includes
    which MCQ option is correct."""

    question_id: uuid.UUID
    order: int
    marks: int
    type: QuestionType
    title: str
    description: str
    options: list[MCQOptionPublic] = []


class ExistingAnswer(BaseModel):
    question_id: uuid.UUID
    answer_text: str | None
    selected_option: uuid.UUID | None
    saved_at: datetime


class ExamSessionStateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    session_id: uuid.UUID
    exam_id: uuid.UUID
    exam_title: str
    status: ExamSessionStatus
    started_at: datetime | None
    expires_at: datetime | None
    remaining_seconds: int
    questions: list[SessionQuestionPublic]
    answers: list[ExistingAnswer]
    webcam_required: bool = False
    fullscreen_required: bool = False
    tab_detection_enabled: bool = True


class AnswerSaveRequest(BaseModel):
    answer_text: str | None = None
    selected_option: uuid.UUID | None = None


class AnswerSaveResponse(BaseModel):
    question_id: uuid.UUID
    saved_at: datetime
    remaining_seconds: int


class SessionSubmitResponse(BaseModel):
    session_id: uuid.UUID
    status: ExamSessionStatus
    submitted_at: datetime
