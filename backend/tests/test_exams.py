import uuid
from datetime import datetime, timedelta, timezone

from app.models.enums import ExamSessionStatus, UserRole
from tests.helpers import auth_headers, create_user


def _iso(dt: datetime) -> str:
    return dt.isoformat()


def test_full_exam_lifecycle(client, db_session):
    examiner = create_user(db_session, "examiner@example.com", UserRole.EXAMINER)
    student = create_user(db_session, "student@example.com", UserRole.STUDENT)

    # Student cannot create questions
    forbidden = client.post(
        "/api/v1/questions",
        json={
            "type": "MCQ",
            "title": "2+2?",
            "description": "What is 2+2?",
            "marks": 5,
            "subject": "Math",
            "topic": "Arithmetic",
            "options": [
                {"option_text": "3", "is_correct": False},
                {"option_text": "4", "is_correct": True},
            ],
        },
        headers=auth_headers(student),
    )
    assert forbidden.status_code == 403

    # Examiner creates an MCQ question
    q_resp = client.post(
        "/api/v1/questions",
        json={
            "type": "MCQ",
            "title": "2+2?",
            "description": "What is 2+2?",
            "marks": 5,
            "difficulty": "EASY",
            "subject": "Math",
            "topic": "Arithmetic",
            "options": [
                {"option_text": "3", "is_correct": False},
                {"option_text": "4", "is_correct": True},
            ],
        },
        headers=auth_headers(examiner),
    )
    assert q_resp.status_code == 201, q_resp.text
    question = q_resp.json()
    correct_option_id = next(o["id"] for o in question["options"] if o["is_correct"])

    # MCQ requires >=2 options and at least one correct
    invalid_q = client.post(
        "/api/v1/questions",
        json={
            "type": "MCQ",
            "title": "Bad question",
            "description": "desc",
            "marks": 1,
            "subject": "Math",
            "topic": "Arithmetic",
            "options": [{"option_text": "only one", "is_correct": False}],
        },
        headers=auth_headers(examiner),
    )
    assert invalid_q.status_code == 422

    # Examiner creates a DRAFT exam
    now = datetime.now(timezone.utc)
    exam_resp = client.post(
        "/api/v1/exams",
        json={
            "title": "Midterm",
            "duration_minutes": 30,
            "start_time": _iso(now - timedelta(minutes=1)),
            "end_time": _iso(now + timedelta(hours=1)),
            "passing_marks": 3,
            "randomize_questions": False,
            "randomize_options": False,
        },
        headers=auth_headers(examiner),
    )
    assert exam_resp.status_code == 201, exam_resp.text
    exam = exam_resp.json()
    assert exam["status"] == "DRAFT"

    # Cannot publish an exam with no questions
    empty_publish = client.post(f"/api/v1/exams/{exam['id']}/publish", headers=auth_headers(examiner))
    assert empty_publish.status_code == 422

    # Add the question to the exam
    add_resp = client.post(
        f"/api/v1/exams/{exam['id']}/questions",
        json={"question_id": question["id"]},
        headers=auth_headers(examiner),
    )
    assert add_resp.status_code == 200, add_resp.text
    assert add_resp.json()["question_count"] == 1
    assert add_resp.json()["total_marks"] == 5

    # A different examiner cannot publish someone else's exam
    other_examiner = create_user(db_session, "other-examiner@example.com", UserRole.EXAMINER)
    forbidden_publish = client.post(f"/api/v1/exams/{exam['id']}/publish", headers=auth_headers(other_examiner))
    assert forbidden_publish.status_code == 403

    # Student cannot see a DRAFT exam
    student_sees_draft = client.get(f"/api/v1/exams/{exam['id']}", headers=auth_headers(student))
    assert student_sees_draft.status_code == 404

    # Publish
    publish_resp = client.post(f"/api/v1/exams/{exam['id']}/publish", headers=auth_headers(examiner))
    assert publish_resp.status_code == 200, publish_resp.text
    assert publish_resp.json()["status"] == "PUBLISHED"

    # Now the student can see it
    student_sees_published = client.get(f"/api/v1/exams/{exam['id']}", headers=auth_headers(student))
    assert student_sees_published.status_code == 200

    # Student starts the exam
    start_resp = client.post(f"/api/v1/exams/{exam['id']}/start", headers=auth_headers(student))
    assert start_resp.status_code == 200, start_resp.text
    state = start_resp.json()
    assert state["status"] == "IN_PROGRESS"
    assert state["remaining_seconds"] > 0
    assert len(state["questions"]) == 1

    # Correct answers are never exposed to the student
    session_question = state["questions"][0]
    assert "is_correct" not in session_question["options"][0]

    session_id = state["session_id"]
    question_id = session_question["question_id"]

    # Starting again resumes the same in-progress session (no duplicate)
    resume_resp = client.post(f"/api/v1/exams/{exam['id']}/start", headers=auth_headers(student))
    assert resume_resp.status_code == 200
    assert resume_resp.json()["session_id"] == session_id

    # Autosave an answer
    save_resp = client.put(
        f"/api/v1/sessions/{session_id}/answers/{question_id}",
        json={"selected_option": correct_option_id},
        headers=auth_headers(student),
    )
    assert save_resp.status_code == 200, save_resp.text
    assert save_resp.json()["remaining_seconds"] > 0

    # Fetching state again reflects the saved answer
    state_resp = client.get(f"/api/v1/sessions/{session_id}", headers=auth_headers(student))
    assert state_resp.status_code == 200
    saved_answers = state_resp.json()["answers"]
    assert len(saved_answers) == 1
    assert saved_answers[0]["selected_option"] == correct_option_id

    # Another student cannot access this session
    other_student = create_user(db_session, "other-student@example.com", UserRole.STUDENT)
    stolen = client.get(f"/api/v1/sessions/{session_id}", headers=auth_headers(other_student))
    assert stolen.status_code == 403

    # Submit
    submit_resp = client.post(f"/api/v1/sessions/{session_id}/submit", headers=auth_headers(student))
    assert submit_resp.status_code == 200
    assert submit_resp.json()["status"] == "SUBMITTED"

    # Cannot autosave after submission
    late_save = client.put(
        f"/api/v1/sessions/{session_id}/answers/{question_id}",
        json={"selected_option": correct_option_id},
        headers=auth_headers(student),
    )
    assert late_save.status_code == 409

    # Cannot start the same exam again once already attempted
    restart = client.post(f"/api/v1/exams/{exam['id']}/start", headers=auth_headers(student))
    assert restart.status_code == 409


def test_timer_auto_submits_expired_session(client, db_session):
    from app.models.exam_session import ExamSession

    examiner = create_user(db_session, "examiner2@example.com", UserRole.EXAMINER)
    student = create_user(db_session, "student2@example.com", UserRole.STUDENT)

    q_resp = client.post(
        "/api/v1/questions",
        json={
            "type": "MCQ",
            "title": "Capital of France?",
            "description": "Pick the capital of France.",
            "marks": 2,
            "subject": "Geography",
            "topic": "Capitals",
            "options": [
                {"option_text": "Paris", "is_correct": True},
                {"option_text": "Rome", "is_correct": False},
            ],
        },
        headers=auth_headers(examiner),
    )
    question_id = q_resp.json()["id"]

    now = datetime.now(timezone.utc)
    exam_resp = client.post(
        "/api/v1/exams",
        json={
            "title": "Quick Quiz",
            "duration_minutes": 30,
            "start_time": _iso(now - timedelta(minutes=5)),
            "end_time": _iso(now + timedelta(hours=2)),
        },
        headers=auth_headers(examiner),
    )
    exam_id = exam_resp.json()["id"]
    client.post(f"/api/v1/exams/{exam_id}/questions", json={"question_id": question_id}, headers=auth_headers(examiner))
    client.post(f"/api/v1/exams/{exam_id}/publish", headers=auth_headers(examiner))

    start_resp = client.post(f"/api/v1/exams/{exam_id}/start", headers=auth_headers(student))
    session_id = start_resp.json()["session_id"]

    # Simulate time passing by forcing expires_at into the past directly in the DB.
    session = db_session.query(ExamSession).filter(ExamSession.id == uuid.UUID(session_id)).first()
    session.expires_at = datetime.now(timezone.utc) - timedelta(seconds=5)
    db_session.commit()

    state_resp = client.get(f"/api/v1/sessions/{session_id}", headers=auth_headers(student))
    assert state_resp.status_code == 200
    assert state_resp.json()["status"] == "AUTO_SUBMITTED"
    assert state_resp.json()["remaining_seconds"] == 0

    # An expired session can no longer accept answers
    save_resp = client.put(
        f"/api/v1/sessions/{session_id}/answers/{question_id}",
        json={},
        headers=auth_headers(student),
    )
    assert save_resp.status_code == 409
