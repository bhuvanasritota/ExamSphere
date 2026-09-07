import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import CodingSubmissionStatus


class CodingSubmissionRequest(BaseModel):
    language: str = Field(default="python")
    source_code: str = Field(min_length=1)


class TestCaseResult(BaseModel):
    test_case_id: uuid.UUID
    is_hidden: bool
    passed: bool
    input: str | None = None
    expected_output: str | None = None
    actual_output: str | None = None
    execution_time: float
    timed_out: bool


class CodingSubmissionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    status: CodingSubmissionStatus
    score: float
    execution_time: float | None
    submitted_at: datetime
    results: list[TestCaseResult]
