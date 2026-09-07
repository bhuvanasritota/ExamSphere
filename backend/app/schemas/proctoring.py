import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import ProctoringEventType, ProctoringSeverity


class ProctoringEventCreate(BaseModel):
    event_type: ProctoringEventType
    event_metadata: dict | None = None
    client_timestamp: datetime | None = None  # informational only -- server clock is authoritative


class ProctoringEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    event_type: ProctoringEventType
    severity: ProctoringSeverity
    timestamp: datetime
    risk_score: float  # session's cumulative risk score after this event
