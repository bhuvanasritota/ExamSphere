from datetime import datetime, timedelta, timezone

from app.models.enums import UserRole
from tests.helpers import auth_headers, create_user


def _setup_session(client, db_session):
    examiner = create_user(db_session, "proc-examiner@example.com", UserRole.EXAMINER)
    student = create_user(db_session, "proc-student@example.com", UserRole.STUDENT)

    q_resp = client.post(
        "/api/v1/questions",
        json={
            "type": "MCQ",
            "title": "1+1?",
            "description": "What is 1+1?",
            "marks": 1,
            "subject": "Math",
            "topic": "Arithmetic",
            "options": [
                {"option_text": "2", "is_correct": True},
                {"option_text": "3", "is_correct": False},
            ],
        },
        headers=auth_headers(examiner),
    )
    question_id = q_resp.json()["id"]

    now = datetime.now(timezone.utc)
    exam_resp = client.post(
        "/api/v1/exams",
        json={
            "title": "Proctored Quiz",
            "duration_minutes": 30,
            "start_time": (now - timedelta(minutes=1)).isoformat(),
            "end_time": (now + timedelta(hours=1)).isoformat(),
            "webcam_required": True,
            "tab_detection_enabled": True,
        },
        headers=auth_headers(examiner),
    )
    exam_id = exam_resp.json()["id"]
    client.post(f"/api/v1/exams/{exam_id}/questions", json={"question_id": question_id}, headers=auth_headers(examiner))
    client.post(f"/api/v1/exams/{exam_id}/publish", headers=auth_headers(examiner))

    start_resp = client.post(f"/api/v1/exams/{exam_id}/start", headers=auth_headers(student))
    session_id = start_resp.json()["session_id"]
    return student, session_id


def test_proctoring_event_increases_risk_score(client, db_session):
    student, session_id = _setup_session(client, db_session)

    resp = client.post(
        f"/api/v1/sessions/{session_id}/proctoring-events",
        json={"event_type": "TAB_SWITCH"},
        headers=auth_headers(student),
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["severity"] == "MEDIUM"
    assert body["risk_score"] == 5.0


def test_repeated_events_escalate_severity(client, db_session):
    student, session_id = _setup_session(client, db_session)

    scores = []
    for _ in range(5):
        resp = client.post(
            f"/api/v1/sessions/{session_id}/proctoring-events",
            json={"event_type": "TAB_SWITCH"},
            headers=auth_headers(student),
        )
        scores.append(resp.json())

    assert [s["severity"] for s in scores] == ["MEDIUM", "MEDIUM", "MEDIUM", "HIGH", "HIGH"]
    assert scores[-1]["risk_score"] == 5.0 * 3 + 15.0 * 2


def test_window_focus_does_not_add_risk(client, db_session):
    student, session_id = _setup_session(client, db_session)

    client.post(
        f"/api/v1/sessions/{session_id}/proctoring-events",
        json={"event_type": "TAB_SWITCH"},
        headers=auth_headers(student),
    )
    resp = client.post(
        f"/api/v1/sessions/{session_id}/proctoring-events",
        json={"event_type": "WINDOW_FOCUS"},
        headers=auth_headers(student),
    )
    assert resp.json()["risk_score"] == 5.0


def test_risk_score_caps_at_100(client, db_session):
    student, session_id = _setup_session(client, db_session)

    last = None
    for _ in range(20):
        resp = client.post(
            f"/api/v1/sessions/{session_id}/proctoring-events",
            json={"event_type": "MULTIPLE_FACES"},
            headers=auth_headers(student),
        )
        last = resp.json()
    assert last["risk_score"] == 100.0


def test_cannot_log_proctoring_event_for_another_students_session(client, db_session):
    _, session_id = _setup_session(client, db_session)
    other_student = create_user(db_session, "proc-other-student@example.com", UserRole.STUDENT)

    resp = client.post(
        f"/api/v1/sessions/{session_id}/proctoring-events",
        json={"event_type": "TAB_SWITCH"},
        headers=auth_headers(other_student),
    )
    assert resp.status_code == 403
