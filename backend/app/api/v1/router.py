from fastapi import APIRouter

from app.api.v1 import auth, exam_sessions, exams, questions, test_cases

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(questions.router)
api_router.include_router(test_cases.router)
api_router.include_router(exams.router)
api_router.include_router(exam_sessions.router)
