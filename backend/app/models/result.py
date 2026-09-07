import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin
import enum


class PassStatus(str, enum.Enum):
    PASS = "PASS"
    FAIL = "FAIL"


class Result(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "results"

    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("exam_sessions.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    total_marks: Mapped[int] = mapped_column(Integer, nullable=False)
    obtained_marks: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    percentage: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    grade: Mapped[str | None] = mapped_column(String(5), nullable=True)
    pass_status: Mapped[PassStatus] = mapped_column(Enum(PassStatus, name="pass_status"), nullable=False)
    rank: Mapped[int | None] = mapped_column(Integer, nullable=True)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    session = relationship("ExamSession", back_populates="result")
