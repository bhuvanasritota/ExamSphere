from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.websocket.routes import router as websocket_router

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="0.1.0",
    description="Distributed Online Examination Platform API",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_PREFIX)
app.include_router(websocket_router)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    """Liveness/readiness probe target for Docker/Kubernetes."""
    return {"status": "ok", "service": settings.PROJECT_NAME}
