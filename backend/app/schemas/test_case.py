import uuid

from pydantic import BaseModel, ConfigDict, Field


class TestCaseCreate(BaseModel):
    input: str = ""
    expected_output: str
    is_hidden: bool = False
    time_limit_seconds: float = Field(gt=0, le=10, default=2.0)


class TestCaseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    input: str
    expected_output: str
    is_hidden: bool
    time_limit_seconds: float


class TestCasePublic(BaseModel):
    """Shape shown to students -- hidden test cases never reveal their
    input/expected_output, only that they exist and (after run) whether
    they passed."""

    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    input: str | None
    expected_output: str | None
    is_hidden: bool
