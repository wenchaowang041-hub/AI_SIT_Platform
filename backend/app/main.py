from fastapi import FastAPI

from app.api.routes_health import router as health_router
from app.api.routes_tasks import router as tasks_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.base import Base
from app.db.session import engine

settings = get_settings()
configure_logging()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI-SIT MVP backend for Kunpeng 920 + openEuler environments.",
)


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)


app.include_router(health_router)
app.include_router(tasks_router)
