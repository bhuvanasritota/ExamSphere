import math
import random
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, selectinload

from app.api.v1.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.enums import ExamStatus, QuestionDifficulty, UserRole
from app.models.exam import Exam, ExamQuestion
from app.models.question import Question
from app.models.user import User
from app.schemas.exam import (
    ExamCreate,
    ExamGenerateQuestions,
    ExamListItem,
    ExamQuestionAdd,
    ExamResponse,
)
from app.utils.time import to_utc

router = APIRouter(prefix="/exams", tags=["exams"])

EXAMINER_OR_ADMIN = require_roles(UserRole.EXAMINER, UserRole.ADMIN)


def _to_exam_response(exam: Exam) -> ExamResponse:
    data = ExamResponse.model_validate(exam)
    data.question_count = len(exam.exam_questions)
    return data


def _get_owned_exam(exam_id: uuid.UUID, current_user: User, db: Session) -> Exam:
    exam = (
        db.query(Exam)
        .options(selectinload(Exam.exam_questions))
        .filter(Exam.id == exam_id)
        .first()
    )
    if not exam:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exam not found")
    if current_user.role != UserRole.ADMIN and exam.created_by != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not own this exam")
    return exam


@router.post("", response_model=ExamResponse, status_code=status.HTTP_201_CREATED)
def create_exam(
    payload: ExamCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(EXAMINER_OR_ADMIN),
) -> ExamResponse:
    exam = Exam(
        title=payload.title,
        description=payload.description,
        instructions=payload.instructions,
        duration_minutes=payload.duration_minutes,
        start_time=payload.start_time,
        end_time=payload.end_time,
        total_marks=0,
        passing_marks=payload.passing_marks,
        status=ExamStatus.DRAFT,
        randomize_questions=payload.randomize_questions,
        randomize_options=payload.randomize_options,
        webcam_required=payload.webcam_required,
        fullscreen_required=payload.fullscreen_required,
        tab_detection_enabled=payload.tab_detection_enabled,
        created_by=current_user.id,
    )
    db.add(exam)
    db.commit()
    db.refresh(exam)
    return _to_exam_response(exam)


@router.get("", response_model=list[ExamListItem])
def list_exams(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Exam]:
    query = db.query(Exam)
    if current_user.role == UserRole.STUDENT:
        query = query.filter(Exam.status.in_([ExamStatus.PUBLISHED, ExamStatus.ACTIVE, ExamStatus.COMPLETED]))
    elif current_user.role == UserRole.EXAMINER:
        query = query.filter(Exam.created_by == current_user.id)
    # ADMIN sees everything
    return query.order_by(Exam.start_time.desc()).all()


@router.get("/{exam_id}", response_model=ExamResponse)
def get_exam(
    exam_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ExamResponse:
    exam = (
        db.query(Exam)
        .options(selectinload(Exam.exam_questions))
        .filter(Exam.id == exam_id)
        .first()
    )
    if not exam:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exam not found")

    if current_user.role == UserRole.STUDENT and exam.status == ExamStatus.DRAFT:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exam not found")

    return _to_exam_response(exam)


@router.post("/{exam_id}/questions", response_model=ExamResponse)
def add_question_to_exam(
    exam_id: uuid.UUID,
    payload: ExamQuestionAdd,
    db: Session = Depends(get_db),
    current_user: User = Depends(EXAMINER_OR_ADMIN),
) -> ExamResponse:
    exam = _get_owned_exam(exam_id, current_user, db)
    if exam.status != ExamStatus.DRAFT:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Only DRAFT exams can be edited")

    question = db.query(Question).filter(Question.id == payload.question_id).first()
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")

    already_added = any(eq.question_id == question.id for eq in exam.exam_questions)
    if already_added:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Question is already in this exam")

    next_order = len(exam.exam_questions)
    marks = payload.marks or question.marks

    db.add(
        ExamQuestion(
            exam_id=exam.id,
            question_id=question.id,
            order=payload.order if payload.order is not None else next_order,
            marks=marks,
        )
    )
    exam.total_marks += marks
    db.commit()
    db.refresh(exam)
    return _to_exam_response(exam)


@router.delete("/{exam_id}/questions/{question_id}", response_model=ExamResponse)
def remove_question_from_exam(
    exam_id: uuid.UUID,
    question_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(EXAMINER_OR_ADMIN),
) -> ExamResponse:
    exam = _get_owned_exam(exam_id, current_user, db)
    if exam.status != ExamStatus.DRAFT:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Only DRAFT exams can be edited")

    link = db.query(ExamQuestion).filter(
        ExamQuestion.exam_id == exam.id, ExamQuestion.question_id == question_id
    ).first()
    if not link:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question is not part of this exam")

    exam.total_marks = max(0, exam.total_marks - link.marks)
    db.delete(link)
    db.commit()
    db.refresh(exam)
    return _to_exam_response(exam)


@router.post("/{exam_id}/generate-questions", response_model=ExamResponse)
def generate_questions(
    exam_id: uuid.UUID,
    payload: ExamGenerateQuestions,
    db: Session = Depends(get_db),
    current_user: User = Depends(EXAMINER_OR_ADMIN),
) -> ExamResponse:
    """Auto-populate an exam from the question bank using a difficulty
    distribution (e.g. 30% easy / 50% medium / 20% hard), optionally scoped
    to a subject/topic. Raises if the bank can't satisfy the requested count
    for any difficulty tier -- we never silently return fewer questions than
    asked for."""
    exam = _get_owned_exam(exam_id, current_user, db)
    if exam.status != ExamStatus.DRAFT:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Only DRAFT exams can be edited")

    already_added_ids = {eq.question_id for eq in exam.exam_questions}

    targets = {
        QuestionDifficulty.EASY: math.floor(payload.count * payload.distribution.easy_pct / 100),
        QuestionDifficulty.MEDIUM: math.floor(payload.count * payload.distribution.medium_pct / 100),
        QuestionDifficulty.HARD: math.floor(payload.count * payload.distribution.hard_pct / 100),
    }
    assigned = sum(targets.values())
    targets[QuestionDifficulty.MEDIUM] += payload.count - assigned

    selected: list[Question] = []
    for difficulty, needed in targets.items():
        if needed <= 0:
            continue
        query = db.query(Question).filter(
            Question.difficulty == difficulty, ~Question.id.in_(already_added_ids)
        )
        if payload.subject:
            query = query.filter(Question.subject == payload.subject)
        if payload.topic:
            query = query.filter(Question.topic == payload.topic)

        pool = query.all()
        if len(pool) < needed:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    f"Not enough {difficulty.value} questions available: "
                    f"requested {needed}, found {len(pool)}. Add more questions "
                    f"to the bank or lower the requested count/distribution."
                ),
            )
        selected.extend(random.sample(pool, needed))

    next_order = len(exam.exam_questions)
    for i, question in enumerate(selected):
        db.add(
            ExamQuestion(
                exam_id=exam.id,
                question_id=question.id,
                order=next_order + i,
                marks=payload.marks_per_question,
            )
        )
        exam.total_marks += payload.marks_per_question

    db.commit()
    db.refresh(exam)
    return _to_exam_response(exam)


@router.post("/{exam_id}/publish", response_model=ExamResponse)
def publish_exam(
    exam_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(EXAMINER_OR_ADMIN),
) -> ExamResponse:
    exam = _get_owned_exam(exam_id, current_user, db)
    if exam.status != ExamStatus.DRAFT:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Only DRAFT exams can be published")
    if not exam.exam_questions:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Cannot publish an exam with no questions")
    if to_utc(exam.end_time) <= datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Cannot publish an exam whose end_time is in the past")

    exam.status = ExamStatus.PUBLISHED
    db.commit()
    db.refresh(exam)
    return _to_exam_response(exam)
