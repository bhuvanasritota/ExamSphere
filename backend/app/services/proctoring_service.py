"""
Proctoring event ingestion and risk scoring.

Severity starts from a base level per event type, then escalates if the same
event type recurs repeatedly within a session (a single tab switch is a
MEDIUM signal; a fifth one is HIGH) -- students get some benefit of the
doubt, but a pattern of behaviour is weighted more heavily than an isolated
blip. WINDOW_FOCUS is a recovery signal (the student came back), not a
violation, so it is recorded for the audit trail but does not add to risk.

The score is a simple, transparent additive model capped at 100, intended
to flag sessions for human review -- it does not itself fail a student.
"""
from datetime import datetime, timezone

from sqlalchemy.orm import Session as DBSession

from app.models.enums import ProctoringEventType, ProctoringSeverity
from app.models.exam_session import ExamSession
from app.models.proctoring import ProctoringEvent

BASE_SEVERITY: dict[ProctoringEventType, ProctoringSeverity] = {
    ProctoringEventType.TAB_SWITCH: ProctoringSeverity.MEDIUM,
    ProctoringEventType.FULLSCREEN_EXIT: ProctoringSeverity.MEDIUM,
    ProctoringEventType.WINDOW_BLUR: ProctoringSeverity.LOW,
    ProctoringEventType.WINDOW_FOCUS: ProctoringSeverity.LOW,
    ProctoringEventType.NO_FACE: ProctoringSeverity.MEDIUM,
    ProctoringEventType.MULTIPLE_FACES: ProctoringSeverity.HIGH,
    ProctoringEventType.CAMERA_DISABLED: ProctoringSeverity.HIGH,
    ProctoringEventType.CAMERA_DISCONNECTED: ProctoringSeverity.HIGH,
}

# Events that are purely informational / a "things are fine again" signal
# and should never themselves add to the risk score.
NON_SCORING_EVENTS = {ProctoringEventType.WINDOW_FOCUS}

SEVERITY_WEIGHT: dict[ProctoringSeverity, float] = {
    ProctoringSeverity.LOW: 2.0,
    ProctoringSeverity.MEDIUM: 5.0,
    ProctoringSeverity.HIGH: 15.0,
}

# After this many occurrences of the *same* event type in one session,
# severity escalates to HIGH regardless of its base level.
ESCALATION_THRESHOLD = 3

MAX_RISK_SCORE = 100.0


def _escalate(event_type: ProctoringEventType, prior_count: int) -> ProctoringSeverity:
    if prior_count >= ESCALATION_THRESHOLD:
        return ProctoringSeverity.HIGH
    return BASE_SEVERITY.get(event_type, ProctoringSeverity.LOW)


def record_event(
    session: ExamSession,
    event_type: ProctoringEventType,
    metadata: dict | None,
    db: DBSession,
) -> ProctoringEvent:
    prior_count = (
        db.query(ProctoringEvent)
        .filter(ProctoringEvent.session_id == session.id, ProctoringEvent.event_type == event_type)
        .count()
    )
    severity = _escalate(event_type, prior_count)

    event = ProctoringEvent(
        session_id=session.id,
        event_type=event_type,
        timestamp=datetime.now(timezone.utc),
        event_metadata=metadata,
        severity=severity,
    )
    db.add(event)

    if event_type not in NON_SCORING_EVENTS:
        weight = SEVERITY_WEIGHT[severity]
        session.risk_score = min(MAX_RISK_SCORE, session.risk_score + weight)

    db.commit()
    db.refresh(event)
    return event
