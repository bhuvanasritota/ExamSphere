import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.enums import QuestionDifficulty, QuestionType


class MCQOptionCreate(BaseModel):
    option_text: str = Field(min_length=1)
    is_correct: bool = False


class MCQOptionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    option_text: str
    is_correct: bool


class MCQOptionPublic(BaseModel):
    """Option shape sent to students taking an exam — never exposes is_correct."""

    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    option_text: str


class QuestionCreate(BaseModel):
    type: QuestionType
    title: str = Field(min_length=3, max_length=500)
    description: str = Field(min_length=1)
    marks: int = Field(gt=0, default=1)
    difficulty: QuestionDifficulty = QuestionDifficulty.MEDIUM
    subject: str = Field(min_length=1, max_length=120)
    topic: str = Field(min_length=1, max_length=120)
    explanation: str | None = None
    options: list[MCQOptionCreate] | None = None

    @model_validator(mode="after")
    def validate_mcq_options(self) -> "QuestionCreate":
        if self.type == QuestionType.MCQ:
            if not self.options or len(self.options) < 2:
                raise ValueError("MCQ questions require at least 2 options")
            if not any(o.is_correct for o in self.options):
                raise ValueError("MCQ questions require at least 1 correct option")
        return self


class QuestionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    type: QuestionType
    title: str
    description: str
    marks: int
    difficulty: QuestionDifficulty
    subject: str
    topic: str
    explanation: str | None
    options: list[MCQOptionResponse] = []


class QuestionListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    type: QuestionType
    title: str
    marks: int
    difficulty: QuestionDifficulty
    subject: str
    topic: str
