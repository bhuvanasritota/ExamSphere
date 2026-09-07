import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, selectinload

from app.api.v1.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.answer import Answer, AnswerVersion
from app.models.coding import CodingSubmission, TestCase as TestCaseModel
from app.models.enums import ExamSessionStatus, ExamStatus, QuestionType, UserRole
from app.models.exam import Exam
from app.models.exam_session import ExamSession
from app.models.question import MCQOption, Question
from app.models.user import User
from app.schemas.coding import CodingSubmissionRequest, CodingSubmissionResponse
from app.schemas.exam_session import (
    AnswerSaveRequest,
    AnswerSaveResponse,
    ExamSessionStateResponse,
    SessionSubmitResponse,
)
from app.schemas.proctoring import ProctoringEventCreate, ProctoringEventResponse
from app.services.coding_evaluation_service import evaluate_submission
from app.services.exam_session_service import (
    auto_submit_if_expired,
    build_session_state,
    compute_expiry,
    remaining_seconds,
)
from app.services.proctoring_service import record_event
from app.utils.time import to_utc

router = APIRouter(tags=["exam-sessions"])

STUDENT_ONLY = require_roles(UserRole.STUDENT)


def _get_active_session(session_id: uuid.UUID, current_user: User, db: Session) -> ExamSession:
    session = (
        db.query(ExamSession)
        .options(selectinload(ExamSession.answers), selectinload(ExamSession.exam))
        .filter(ExamSession.id == session_id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    if session.student_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This is not your exam session")
    return auto_submit_if_expired(session, db)


@router.post("/exams/{exam_id}/start", response_model=ExamSessionStateResponse)
def start_exam(
    exam_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(STUDENT_ONLY),
) -> ExamSessionStateResponse:
    exam = (
        db.query(Exam)
        .options(selectinload(Exam.exam_questions))
        .filter(Exam.id == exam_id)
        .first()
    )
    if not exam:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exam not found")
    if exam.status not in (ExamStatus.PUBLISHED, ExamStatus.ACTIVE):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This exam is not open for attempts")

    now = datetime.now(timezone.utc)
    if now < to_utc(exam.start_time):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This exam has not started yet")
    if now > to_utc(exam.end_time):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This exam window has closed")

    existing = (
        db.query(ExamSession)
        .options(selectinload(ExamSession.answers), selectinload(ExamSession.exam))
        .filter(
            ExamSession.exam_id == exam.id,
            ExamSession.student_id == current_user.id,
            ExamSession.status == ExamSessionStatus.IN_PROGRESS,
        )
        .first()
    )
    if existing:
        existing = auto_submit_if_expired(existing, db)
        if existing.status == ExamSessionStatus.IN_PROGRESS:
            return build_session_state(existing, db)

    already_attempted = (
        db.query(ExamSession)
        .filter(ExamSession.exam_id == exam.id, ExamSession.student_id == current_user.id)
        .first()
    )
    if already_attempted:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="You have already attempted this exam")

    session = ExamSession(
        exam_id=exam.id,
        student_id=current_user.id,
        started_at=now,
        expires_at=compute_expiry(exam, now),
        status=ExamSessionStatus.IN_PROGRESS,
        risk_score=0.0,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    session.exam = exam
    session.answers = []
    return build_session_state(session, db)


@router.get("/sessions/{session_id}", response_model=ExamSessionStateResponse)
def get_session_state(
    session_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(STUDENT_ONLY),
) -> ExamSessionStateResponse:
    session = _get_active_session(session_id, current_user, db)
    return build_session_state(session, db)


@router.put("/sessions/{session_id}/answers/{question_id}", response_model=AnswerSaveResponse)
def autosave_answer(
    session_id: uuid.UUID,
    question_id: uuid.UUID,
    payload: AnswerSaveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(STUDENT_ONLY),
) -> AnswerSaveResponse:
    session = _get_active_session(session_id, current_user, db)
    if session.status != ExamSessionStatus.IN_PROGRESS:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This session is no longer active")

    question = db.query(Question).filter(Question.id == question_id).first()
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")

    if payload.selected_option and question.type == QuestionType.MCQ:
        valid_option = (
            db.query(MCQOption)
            .filter(MCQOption.id == payload.selected_option, MCQOption.question_id == question.id)
            .first()
        )
        if not valid_option:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid option for this question")

    now = datetime.now(timezone.utc)
    answer = (
        db.query(Answer)
        .filter(Answer.session_id == session.id, Answer.question_id == question_id)
        .first()
    )
    if answer is None:
        answer = Answer(
            session_id=session.id,
            question_id=question_id,
            answer_text=payload.answer_text,
            selected_option=payload.selected_option,
            saved_at=now,
        )
        db.add(answer)
    else:
        answer.answer_text = payload.answer_text
        answer.selected_option = payload.selected_option
        answer.saved_at = now

    db.flush()
    db.add(
        AnswerVersion(
            answer_id=answer.id,
            answer_text=payload.answer_text,
            selected_option=payload.selected_option,
            saved_at=now,
        )
    )
    db.commit()

    return AnswerSaveResponse(question_id=question_id, saved_at=now, remaining_seconds=remaining_seconds(session))


@router.post("/sessions/{session_id}/proctoring-events", response_model=ProctoringEventResponse, status_code=status.HTTP_201_CREATED)
def log_proctoring_event(
    session_id: uuid.UUID,
    payload: ProctoringEventCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(STUDENT_ONLY),
) -> ProctoringEventResponse:
    session = _get_active_session(session_id, current_user, db)
    if session.status != ExamSessionStatus.IN_PROGRESS:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This session is no longer active")

    event = record_event(session, payload.event_type, payload.event_metadata, db)
    return ProctoringEventResponse(
        id=event.id,
        event_type=event.event_type,
        severity=event.severity,
        timestamp=event.timestamp,
        risk_score=session.risk_score,
    )


@router.post(
    "/sessions/{session_id}/questions/{question_id}/coding-submissions",
    response_model=CodingSubmissionResponse,
    status_code=status.HTTP_201_CREATED,
)
def submit_code(
    session_id: uuid.UUID,
    question_id: uuid.UUID,
    payload: CodingSubmissionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(STUDENT_ONLY),
) -> CodingSubmissionResponse:
    session = _get_active_session(session_id, current_user, db)
    if session.status != ExamSessionStatus.IN_PROGRESS:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This session is no longer active")

    question = db.query(Question).filter(Question.id == question_id).first()
    if not question or question.type != QuestionType.CODING:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Coding question not found")

    test_cases = db.query(TestCaseModel).filter(TestCaseModel.question_id == question_id).all()
    if not test_cases:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="This question has no test cases configured yet",
        )

    try:
        submission_status, score, total_time, results = evaluate_submission(
            payload.language, payload.source_code, test_cases
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    now = datetime.now(timezone.utc)
    submission = CodingSubmission(
        session_id=session.id,
        question_id=question_id,
        language=payload.language,
        source_code=payload.source_code,
        submitted_at=now,
        status=submission_status,
        score=score,
        execution_time=total_time,
    )
    db.add(submission)

    # Keep the answer record in sync so the code the student last submitted
    # is shown if they revisit this question (mirrors MCQ autosave behaviour).
    answer = db.query(Answer).filter(Answer.session_id == session.id, Answer.question_id == question_id).first()
    if answer is None:
        answer = Answer(session_id=session.id, question_id=question_id, answer_text=payload.source_code, saved_at=now)
        db.add(answer)
    else:
        answer.answer_text = payload.source_code
        answer.saved_at = now
    db.flush()
    db.add(AnswerVersion(answer_id=answer.id, answer_text=payload.source_code, saved_at=now))

    db.commit()
    db.refresh(submission)

    return CodingSubmissionResponse(
        id=submission.id,
        status=submission.status,
        score=submission.score,
        execution_time=submission.execution_time,
        submitted_at=submission.submitted_at,
        results=results,
    )


@router.post("/sessions/{session_id}/submit", response_model=SessionSubmitResponse)
def submit_session(
    session_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(STUDENT_ONLY),
) -> SessionSubmitResponse:
    session = _get_active_session(session_id, current_user, db)
    if session.status != ExamSessionStatus.IN_PROGRESS:
        return SessionSubmitResponse(
            session_id=session.id,
            status=session.status,
            submitted_at=session.submitted_at or datetime.now(timezone.utc),
        )

    now = datetime.now(timezone.utc)
    session.status = ExamSessionStatus.SUBMITTED
    session.submitted_at = now
    db.commit()

    return SessionSubmitResponse(session_id=session.id, status=session.status, submitted_at=now)
