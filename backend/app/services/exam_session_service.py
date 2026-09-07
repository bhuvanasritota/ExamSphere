"""
Core exam-session logic: starting an attempt, computing the server-authoritative
timer, and deterministically randomizing question/option order per session
(so a refresh always shows the same order without needing extra storage).
"""
import random
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session as DBSession, selectinload

from app.models.enums import ExamSessionStatus
from app.models.exam import Exam
from app.models.exam_session import ExamSession
from app.models.question import Question
from app.schemas.exam_session import ExamSessionStateResponse, ExistingAnswer, SessionQuestionPublic
from app.schemas.question import MCQOptionPublic
from app.utils.time import to_utc


def _now() -> datetime:
    return datetime.now(timezone.utc)


def compute_expiry(exam: Exam, started_at: datetime) -> datetime:
    """The session expires at start + duration, but never after the exam's
    own end_time — a student who starts late still can't run past the
    exam window."""
    by_duration = started_at + timedelta(minutes=exam.duration_minutes)
    return min(by_duration, to_utc(exam.end_time))


def remaining_seconds(session: ExamSession) -> int:
    if session.status != ExamSessionStatus.IN_PROGRESS or not session.expires_at:
        return 0
    delta = (to_utc(session.expires_at) - _now()).total_seconds()
    return max(0, int(delta))


def is_expired(session: ExamSession) -> bool:
    return (
        session.status == ExamSessionStatus.IN_PROGRESS
        and session.expires_at is not None
        and _now() >= to_utc(session.expires_at)
    )


def auto_submit_if_expired(session: ExamSession, db: DBSession) -> ExamSession:
    """Server-side enforcement of the timer: any read or write against an
    expired IN_PROGRESS session flips it to AUTO_SUBMITTED. This means the
    timer is authoritative even if the client never calls /submit."""
    if is_expired(session):
        session.status = ExamSessionStatus.AUTO_SUBMITTED
        session.submitted_at = session.expires_at
        db.commit()
        db.refresh(session)
    return session


def _seeded_shuffle(items: list, seed_parts: tuple) -> list:
    rng = random.Random(hash(seed_parts))
    shuffled = list(items)
    rng.shuffle(shuffled)
    return shuffled


def build_session_state(session: ExamSession, db: DBSession) -> ExamSessionStateResponse:
    exam = session.exam
    exam_questions = list(exam.exam_questions)  # already ordered by `order`

    if exam.randomize_questions:
        exam_questions = _seeded_shuffle(exam_questions, (str(session.id), "questions"))

    question_ids = [eq.question_id for eq in exam_questions]
    questions_by_id: dict = {
        q.id: q
        for q in db.query(Question)
        .options(selectinload(Question.options))
        .filter(Question.id.in_(question_ids))
        .all()
    }

    session_questions: list[SessionQuestionPublic] = []
    for position, eq in enumerate(exam_questions):
        question = questions_by_id[eq.question_id]
        options = list(question.options)
        if exam.randomize_options and options:
            options = _seeded_shuffle(options, (str(session.id), str(question.id)))

        session_questions.append(
            SessionQuestionPublic(
                question_id=question.id,
                order=position,
                marks=eq.marks,
                type=question.type,
                title=question.title,
                description=question.description,
                options=[MCQOptionPublic.model_validate(o) for o in options],
            )
        )

    existing_answers = [
        ExistingAnswer(
            question_id=a.question_id,
            answer_text=a.answer_text,
            selected_option=a.selected_option,
            saved_at=a.saved_at,
        )
        for a in session.answers
    ]

    return ExamSessionStateResponse(
        session_id=session.id,
        exam_id=exam.id,
        exam_title=exam.title,
        status=session.status,
        started_at=session.started_at,
        expires_at=session.expires_at,
        remaining_seconds=remaining_seconds(session),
        questions=session_questions,
        answers=existing_answers,
        webcam_required=exam.webcam_required,
        fullscreen_required=exam.fullscreen_required,
        tab_detection_enabled=exam.tab_detection_enabled,
    )
