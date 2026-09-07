"""
In-memory WebSocket connection registry, keyed by exam session ID.

This is intentionally single-process: it works correctly for local
development and a single-instance deployment. Running multiple backend
replicas (as the Kubernetes HPA manifests in a later phase will allow)
requires swapping this for a Redis pub/sub-backed registry so that a client
connected to replica A still receives events published by replica B — the
interface below is deliberately narrow so that swap is a drop-in change.
"""
import uuid

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: dict[uuid.UUID, list[WebSocket]] = {}

    async def connect(self, session_id: uuid.UUID, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.setdefault(session_id, []).append(websocket)

    def disconnect(self, session_id: uuid.UUID, websocket: WebSocket) -> None:
        connections = self._connections.get(session_id, [])
        if websocket in connections:
            connections.remove(websocket)
        if not connections and session_id in self._connections:
            del self._connections[session_id]

    async def send_to_session(self, session_id: uuid.UUID, message: dict) -> None:
        for ws in list(self._connections.get(session_id, [])):
            await ws.send_json(message)

    def active_count(self, session_id: uuid.UUID) -> int:
        return len(self._connections.get(session_id, []))


manager = ConnectionManager()
