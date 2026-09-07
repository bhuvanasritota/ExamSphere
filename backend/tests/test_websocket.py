from datetime import datetime, timedelta, timezone

from app.core.security import create_access_token
from app.models.enums import UserRole
from tests.helpers import auth_headers, create_user


def test_websocket_timer_sync(client, db_session):
    examiner = create_user(db_session, "ws-examiner@example.com", UserRole.EXAMINER)
    student = create_user(db_session, "ws-student@example.com", UserRole.STUDENT)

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
            "title": "WS Quiz",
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

    token = create_access_token(str(student.id), student.role.value)

    with client.websocket_connect(f"/ws/sessions/{session_id}?token={token}") as websocket:
        message = websocket.receive_json()
        assert message["type"] == "timer"
        assert message["status"] == "IN_PROGRESS"
        assert message["remaining_seconds"] > 0


def test_websocket_rejects_invalid_token(client, db_session):
    examiner = create_user(db_session, "ws-examiner2@example.com", UserRole.EXAMINER)
    student = create_user(db_session, "ws-student2@example.com", UserRole.STUDENT)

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
            "title": "WS Quiz 2",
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

    from starlette.websockets import WebSocketDisconnect

    try:
        with client.websocket_connect(f"/ws/sessions/{session_id}?token=garbage-invalid-token") as websocket:
            websocket.receive_json()
        raised = False
    except WebSocketDisconnect:
        raised = True
    assert raised
