import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.models.enums import CodingSubmissionStatus


class CodingSubmission(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "coding_submissions"

    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("exam_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("questions.id"), nullable=False)

    language: Mapped[str] = mapped_column(String(50), nullable=False)
    source_code: Mapped[str] = mapped_column(Text, nullable=False)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    status: Mapped[CodingSubmissionStatus] = mapped_column(
        Enum(CodingSubmissionStatus, name="coding_submission_status"),
        nullable=False,
        default=CodingSubmissionStatus.QUEUED,
        index=True,
    )
    score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    execution_time: Mapped[float | None] = mapped_column(Float, nullable=True)  # seconds
    memory_usage: Mapped[int | None] = mapped_column(Integer, nullable=True)  # KB

    session = relationship("ExamSession", back_populates="coding_submissions")
    plagiarism_report = relationship(
        "PlagiarismReport",
        back_populates="submission",
        uselist=False,
        cascade="all, delete-orphan",
        foreign_keys="PlagiarismReport.submission_id",
    )


class TestCase(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "test_cases"

    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    input: Mapped[str] = mapped_column(Text, nullable=False)
    expected_output: Mapped[str] = mapped_column(Text, nullable=False)
    is_hidden: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    time_limit_seconds: Mapped[float] = mapped_column(Float, nullable=False, default=2.0)
