import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin


class Answer(UUIDPrimaryKeyMixin, Base):
    """Current (latest) answer state for a question within a session.

    MCQ answers use `selected_option`; subjective/coding text answers use
    `answer_text`. Auto-save history is preserved separately in
    `AnswerVersion` so we never lose intermediate student work.
    """

    __tablename__ = "answers"

    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("exam_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("questions.id"), nullable=False)

    answer_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    selected_option: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("mcq_options.id"), nullable=True
    )

    saved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    session = relationship("ExamSession", back_populates="answers")
    versions = relationship("AnswerVersion", back_populates="answer", cascade="all, delete-orphan")


class AnswerVersion(UUIDPrimaryKeyMixin, Base):
    """Append-only auto-save history for a single Answer."""

    __tablename__ = "answer_versions"

    answer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("answers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    answer_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    selected_option: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    saved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    answer = relationship("Answer", back_populates="versions")
