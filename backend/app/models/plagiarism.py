import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, Float, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID

from app.db.types import PortableJSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.models.enums import RiskLevel


class PlagiarismReport(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "plagiarism_reports"

    submission_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("coding_submissions.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    similarity_percentage: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    matched_submission_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("coding_submissions.id"), nullable=True
    )
    matched_content_metadata: Mapped[dict | None] = mapped_column(PortableJSON, nullable=True)
    risk_level: Mapped[RiskLevel] = mapped_column(Enum(RiskLevel, name="plagiarism_risk_level"), nullable=False, default=RiskLevel.LOW)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    submission = relationship(
        "CodingSubmission", back_populates="plagiarism_report", foreign_keys=[submission_id]
    )
    matched_submission = relationship("CodingSubmission", foreign_keys=[matched_submission_id])
