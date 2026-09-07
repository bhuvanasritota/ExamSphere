"""
Real-time layer for the live exam interface.

Currently provides server-authoritative timer sync: the client opens a
WebSocket per exam session and receives a `timer` tick every few seconds
(and immediately on connect) with the true remaining time and session
status, so a stale client clock or a page refresh can never grant extra
time. Tab-switch/fullscreen/webcam proctoring event ingestion over this
same channel is a natural next addition and is not yet implemented here.
"""
import asyncio
import uuid

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.security import InvalidTokenError, TokenType, decode_token
from app.db.session import SessionLocal
from app.models.enums import ExamSessionStatus
from app.models.exam_session import ExamSession
from app.services.exam_session_service import auto_submit_if_expired, remaining_seconds

router = APIRouter(tags=["websocket"])

TICK_SECONDS = 5.0


@router.websocket("/ws/sessions/{session_id}")
async def exam_session_timer(websocket: WebSocket, session_id: uuid.UUID, token: str) -> None:
    from app.websocket.manager import manager  # local import avoids a circular import at module load time

    try:
        payload = decode_token(token, expected_type=TokenType.ACCESS)
    except InvalidTokenError:
        await websocket.close(code=4401)
        return

    db = SessionLocal()
    try:
        session = db.query(ExamSession).filter(ExamSession.id == session_id).first()
        if not session or str(session.student_id) != payload.get("sub"):
            await websocket.close(code=4403)
            return

        await manager.connect(session_id, websocket)
        try:
            while True:
                session = auto_submit_if_expired(session, db)
                await websocket.send_json(
                    {
                        "type": "timer",
                        "remaining_seconds": remaining_seconds(session),
                        "status": session.status.value,
                    }
                )
                if session.status != ExamSessionStatus.IN_PROGRESS:
                    await websocket.send_json({"type": "session_ended", "status": session.status.value})
                    break

                try:
                    await asyncio.wait_for(websocket.receive_text(), timeout=TICK_SECONDS)
                except asyncio.TimeoutError:
                    pass  # no client message within the tick window -- just send the next tick
        except WebSocketDisconnect:
            pass
        finally:
            manager.disconnect(session_id, websocket)
    finally:
        db.close()
