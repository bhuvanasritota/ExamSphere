"""
Import every model module here so that:
1. `Base.metadata` is aware of all tables (needed for Alembic autogenerate).
2. SQLAlchemy relationship() string references resolve correctly regardless
   of import order elsewhere in the app.
"""
from app.models.user import User  # noqa: F401
from app.models.exam import Exam, ExamQuestion  # noqa: F401
from app.models.question import Question, MCQOption  # noqa: F401
from app.models.exam_session import ExamSession  # noqa: F401
from app.models.answer import Answer, AnswerVersion  # noqa: F401
from app.models.coding import CodingSubmission, TestCase  # noqa: F401
from app.models.subjective import SubjectiveEvaluation  # noqa: F401
from app.models.proctoring import ProctoringEvent  # noqa: F401
from app.models.plagiarism import PlagiarismReport  # noqa: F401
from app.models.result import Result, PassStatus  # noqa: F401
from app.models.audit_log import AuditLog  # noqa: F401
