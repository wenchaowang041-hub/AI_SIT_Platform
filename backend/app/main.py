import logging
from uuid import uuid4

from fastapi import FastAPI
from fastapi import Request

from app.api.routes_health import router as health_router
from app.api.routes_tasks import router as tasks_router
from app.core.config import get_settings
from app.core.context import bind_request_id, reset_context
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging

settings = get_settings()
configure_logging()
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI-SIT MVP backend for Kunpeng 920 + openEuler environments.",
)


@app.middleware("http")
async def request_context_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid4()))
    token = bind_request_id(request_id)
    logger.info("Incoming request %s %s", request.method, request.url.path)
    try:
        response = await call_next(request)
    finally:
        reset_context(token)
    response.headers["X-Request-ID"] = request_id
    return response


register_exception_handlers(app)

app.include_router(health_router)
app.include_router(tasks_router)
