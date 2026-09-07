import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID

from app.db.types import PortableJSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.models.enums import ProctoringEventType, ProctoringSeverity


class ProctoringEvent(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "proctoring_events"

    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("exam_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_type: Mapped[ProctoringEventType] = mapped_column(
        Enum(ProctoringEventType, name="proctoring_event_type"), nullable=False, index=True
    )
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    event_metadata: Mapped[dict | None] = mapped_column(PortableJSON, nullable=True)
    severity: Mapped[ProctoringSeverity] = mapped_column(
        Enum(ProctoringSeverity, name="proctoring_severity"), nullable=False, default=ProctoringSeverity.LOW
    )

    session = relationship("ExamSession", back_populates="proctoring_events")
