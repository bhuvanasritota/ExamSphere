import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.v1.deps import require_roles
from app.db.session import get_db
from app.models.coding import TestCase
from app.models.enums import QuestionType, UserRole
from app.models.question import Question
from app.schemas.test_case import TestCaseCreate, TestCaseResponse

router = APIRouter(prefix="/questions/{question_id}/test-cases", tags=["test-cases"])

EXAMINER_OR_ADMIN = require_roles(UserRole.EXAMINER, UserRole.ADMIN)


def _get_coding_question(question_id: uuid.UUID, db: Session) -> Question:
    question = db.query(Question).filter(Question.id == question_id).first()
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")
    if question.type != QuestionType.CODING:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Test cases can only be added to CODING questions")
    return question


@router.post("", response_model=TestCaseResponse, status_code=status.HTTP_201_CREATED)
def add_test_case(
    question_id: uuid.UUID,
    payload: TestCaseCreate,
    db: Session = Depends(get_db),
    current_user=Depends(EXAMINER_OR_ADMIN),
) -> TestCase:
    _get_coding_question(question_id, db)
    test_case = TestCase(
        question_id=question_id,
        input=payload.input,
        expected_output=payload.expected_output,
        is_hidden=payload.is_hidden,
        time_limit_seconds=payload.time_limit_seconds,
    )
    db.add(test_case)
    db.commit()
    db.refresh(test_case)
    return test_case


@router.get("", response_model=list[TestCaseResponse])
def list_test_cases(
    question_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user=Depends(EXAMINER_OR_ADMIN),
) -> list[TestCase]:
    _get_coding_question(question_id, db)
    return db.query(TestCase).filter(TestCase.question_id == question_id).all()


@router.delete("/{test_case_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_test_case(
    question_id: uuid.UUID,
    test_case_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user=Depends(EXAMINER_OR_ADMIN),
) -> None:
    _get_coding_question(question_id, db)
    test_case = db.query(TestCase).filter(TestCase.id == test_case_id, TestCase.question_id == question_id).first()
    if not test_case:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Test case not found")
    db.delete(test_case)
    db.commit()
