import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, selectinload

from app.api.v1.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.enums import QuestionDifficulty, QuestionType, UserRole
from app.models.question import MCQOption, Question
from app.models.user import User
from app.schemas.question import QuestionCreate, QuestionListItem, QuestionResponse

router = APIRouter(prefix="/questions", tags=["question-bank"])

EXAMINER_OR_ADMIN = require_roles(UserRole.EXAMINER, UserRole.ADMIN)


@router.post("", response_model=QuestionResponse, status_code=status.HTTP_201_CREATED)
def create_question(
    payload: QuestionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(EXAMINER_OR_ADMIN),
) -> Question:
    question = Question(
        type=payload.type,
        title=payload.title,
        description=payload.description,
        marks=payload.marks,
        difficulty=payload.difficulty,
        subject=payload.subject,
        topic=payload.topic,
        explanation=payload.explanation,
        created_by=current_user.id,
    )
    db.add(question)
    db.flush()  # obtain question.id before creating dependent options

    if payload.type == QuestionType.MCQ and payload.options:
        for opt in payload.options:
            db.add(MCQOption(question_id=question.id, option_text=opt.option_text, is_correct=opt.is_correct))

    db.commit()
    db.refresh(question)
    return question


@router.get("", response_model=list[QuestionListItem])
def list_questions(
    subject: str | None = None,
    topic: str | None = None,
    difficulty: QuestionDifficulty | None = None,
    type: QuestionType | None = Query(default=None, alias="type"),
    search: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(EXAMINER_OR_ADMIN),
) -> list[Question]:
    query = db.query(Question)
    if subject:
        query = query.filter(Question.subject == subject)
    if topic:
        query = query.filter(Question.topic == topic)
    if difficulty:
        query = query.filter(Question.difficulty == difficulty)
    if type:
        query = query.filter(Question.type == type)
    if search:
        query = query.filter(Question.title.ilike(f"%{search}%"))
    return query.order_by(Question.created_at.desc()).all()


@router.get("/{question_id}", response_model=QuestionResponse)
def get_question(
    question_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(EXAMINER_OR_ADMIN),
) -> Question:
    question = (
        db.query(Question)
        .options(selectinload(Question.options))
        .filter(Question.id == question_id)
        .first()
    )
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")
    return question


@router.put("/{question_id}", response_model=QuestionResponse)
def update_question(
    question_id: uuid.UUID,
    payload: QuestionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(EXAMINER_OR_ADMIN),
) -> Question:
    question = db.query(Question).filter(Question.id == question_id).first()
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")

    question.type = payload.type
    question.title = payload.title
    question.description = payload.description
    question.marks = payload.marks
    question.difficulty = payload.difficulty
    question.subject = payload.subject
    question.topic = payload.topic
    question.explanation = payload.explanation

    if payload.type == QuestionType.MCQ:
        db.query(MCQOption).filter(MCQOption.question_id == question.id).delete()
        for opt in payload.options or []:
            db.add(MCQOption(question_id=question.id, option_text=opt.option_text, is_correct=opt.is_correct))

    db.commit()
    db.refresh(question)
    return question


@router.delete("/{question_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_question(
    question_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(EXAMINER_OR_ADMIN),
) -> None:
    question = db.query(Question).filter(Question.id == question_id).first()
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")
    db.delete(question)
    db.commit()
