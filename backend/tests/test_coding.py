from datetime import datetime, timedelta, timezone

from app.models.enums import UserRole
from tests.helpers import auth_headers, create_user


def _setup_coding_exam(client, db_session):
    examiner = create_user(db_session, "coding-examiner@example.com", UserRole.EXAMINER)
    student = create_user(db_session, "coding-student@example.com", UserRole.STUDENT)

    q_resp = client.post(
        "/api/v1/questions",
        json={
            "type": "CODING",
            "title": "Double the number",
            "description": "Read an integer n from stdin and print 2*n.",
            "marks": 10,
            "subject": "CS",
            "topic": "IO",
        },
        headers=auth_headers(examiner),
    )
    assert q_resp.status_code == 201, q_resp.text
    question_id = q_resp.json()["id"]

    for inp, out, hidden in [("3\n", "6", False), ("10\n", "20", True)]:
        tc_resp = client.post(
            f"/api/v1/questions/{question_id}/test-cases",
            json={"input": inp, "expected_output": out, "is_hidden": hidden, "time_limit_seconds": 2.0},
            headers=auth_headers(examiner),
        )
        assert tc_resp.status_code == 201, tc_resp.text

    now = datetime.now(timezone.utc)
    exam_resp = client.post(
        "/api/v1/exams",
        json={
            "title": "Coding Quiz",
            "duration_minutes": 30,
            "start_time": (now - timedelta(minutes=1)).isoformat(),
            "end_time": (now + timedelta(hours=1)).isoformat(),
        },
        headers=auth_headers(examiner),
    )
    exam_id = exam_resp.json()["id"]
    client.post(f"/api/v1/exams/{exam_id}/questions", json={"question_id": question_id}, headers=auth_headers(examiner))
    client.post(f"/api/v1/exams/{exam_id}/publish", headers=auth_headers(examiner))

    start_resp = client.post(f"/api/v1/exams/{exam_id}/start", headers=auth_headers(student))
    session_id = start_resp.json()["session_id"]
    return student, session_id, question_id


def test_correct_solution_passes_all_test_cases(client, db_session):
    student, session_id, question_id = _setup_coding_exam(client, db_session)

    correct_code = "n = int(input())\nprint(n * 2)\n"
    resp = client.post(
        f"/api/v1/sessions/{session_id}/questions/{question_id}/coding-submissions",
        json={"language": "python", "source_code": correct_code},
        headers=auth_headers(student),
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["status"] == "PASSED"
    assert body["score"] == 100.0
    assert len(body["results"]) == 2

    # The hidden test case must not leak its input/expected/actual output
    hidden_result = next(r for r in body["results"] if r["is_hidden"])
    assert hidden_result["input"] is None
    assert hidden_result["expected_output"] is None
    assert hidden_result["actual_output"] is None
    assert hidden_result["passed"] is True

    # The public one is fully visible
    public_result = next(r for r in body["results"] if not r["is_hidden"])
    assert public_result["expected_output"] == "6"
    assert public_result["actual_output"].strip() == "6"


def test_wrong_solution_partially_fails(client, db_session):
    student, session_id, question_id = _setup_coding_exam(client, db_session)

    wrong_code = "n = int(input())\nprint(n + 1)\n"  # always wrong
    resp = client.post(
        f"/api/v1/sessions/{session_id}/questions/{question_id}/coding-submissions",
        json={"language": "python", "source_code": wrong_code},
        headers=auth_headers(student),
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "FAILED"
    assert body["score"] == 0.0


def test_infinite_loop_times_out(client, db_session):
    student, session_id, question_id = _setup_coding_exam(client, db_session)

    infinite_loop = "while True:\n    pass\n"
    resp = client.post(
        f"/api/v1/sessions/{session_id}/questions/{question_id}/coding-submissions",
        json={"language": "python", "source_code": infinite_loop},
        headers=auth_headers(student),
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "TIMEOUT"
    assert body["results"][0]["timed_out"] is True


def test_runtime_error_is_reported(client, db_session):
    student, session_id, question_id = _setup_coding_exam(client, db_session)

    crashing_code = "raise ValueError('boom')\n"
    resp = client.post(
        f"/api/v1/sessions/{session_id}/questions/{question_id}/coding-submissions",
        json={"language": "python", "source_code": crashing_code},
        headers=auth_headers(student),
    )
    assert resp.status_code == 201
    assert resp.json()["status"] == "ERROR"


def test_unsupported_language_is_rejected(client, db_session):
    student, session_id, question_id = _setup_coding_exam(client, db_session)

    resp = client.post(
        f"/api/v1/sessions/{session_id}/questions/{question_id}/coding-submissions",
        json={"language": "cobol", "source_code": "PRINT SOMETHING."},
        headers=auth_headers(student),
    )
    assert resp.status_code == 422


def test_cannot_add_test_case_to_mcq_question(client, db_session):
    examiner = create_user(db_session, "coding-examiner2@example.com", UserRole.EXAMINER)
    q_resp = client.post(
        "/api/v1/questions",
        json={
            "type": "MCQ",
            "title": "not coding",
            "description": "desc",
            "marks": 1,
            "subject": "X",
            "topic": "Y",
            "options": [
                {"option_text": "a", "is_correct": True},
                {"option_text": "b", "is_correct": False},
            ],
        },
        headers=auth_headers(examiner),
    )
    question_id = q_resp.json()["id"]

    resp = client.post(
        f"/api/v1/questions/{question_id}/test-cases",
        json={"input": "", "expected_output": "x"},
        headers=auth_headers(examiner),
    )
    assert resp.status_code == 422
