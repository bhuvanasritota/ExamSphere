import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import ExamStatus, QuestionDifficulty


class ExamCreate(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    description: str | None = None
    instructions: str | None = None
    duration_minutes: int = Field(gt=0)
    start_time: datetime
    end_time: datetime
    passing_marks: int = Field(ge=0, default=0)
    randomize_questions: bool = False
    randomize_options: bool = False
    webcam_required: bool = False
    fullscreen_required: bool = False
    tab_detection_enabled: bool = True

    @model_validator(mode="after")
    def validate_window(self) -> "ExamCreate":
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class ExamQuestionAdd(BaseModel):
    question_id: uuid.UUID
    marks: int | None = Field(default=None, gt=0)  # defaults to the question's own marks if omitted
    order: int | None = None


class DifficultyDistribution(BaseModel):
    easy_pct: int = Field(ge=0, le=100, default=30)
    medium_pct: int = Field(ge=0, le=100, default=50)
    hard_pct: int = Field(ge=0, le=100, default=20)

    @model_validator(mode="after")
    def validate_sum(self) -> "DifficultyDistribution":
        if self.easy_pct + self.medium_pct + self.hard_pct != 100:
            raise ValueError("easy_pct + medium_pct + hard_pct must sum to 100")
        return self


class ExamGenerateQuestions(BaseModel):
    count: int = Field(gt=0, le=200)
    subject: str | None = None
    topic: str | None = None
    distribution: DifficultyDistribution = DifficultyDistribution()
    marks_per_question: int = Field(gt=0, default=1)


class ExamQuestionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    question_id: uuid.UUID
    order: int
    marks: int


class ExamResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    title: str
    description: str | None
    instructions: str | None
    duration_minutes: int
    start_time: datetime
    end_time: datetime
    total_marks: int
    passing_marks: int
    status: ExamStatus
    randomize_questions: bool
    randomize_options: bool
    webcam_required: bool
    fullscreen_required: bool
    tab_detection_enabled: bool
    created_by: uuid.UUID
    question_count: int = 0


class ExamListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    title: str
    status: ExamStatus
    start_time: datetime
    end_time: datetime
    duration_minutes: int
    total_marks: int
