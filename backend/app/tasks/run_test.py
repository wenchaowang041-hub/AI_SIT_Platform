from __future__ import annotations

from uuid import UUID

from app.core.celery_app import celery_app
from app.db.session import SessionLocal
from app.services.analysis_service import AnalysisService
from app.services.orchestrator import TaskOrchestrator


def enqueue_task_run(task_id: UUID) -> None:
    execute_test_task.delay(str(task_id))


def enqueue_task_reanalyze(task_id: UUID) -> None:
    reanalyze_task.delay(str(task_id))


@celery_app.task(name="app.tasks.run_test.execute_test_task")
def execute_test_task(task_id: str) -> dict:
    with SessionLocal() as session:
        orchestrator = TaskOrchestrator(session)
        return orchestrator.run(UUID(task_id))


@celery_app.task(name="app.tasks.run_test.reanalyze_task")
def reanalyze_task(task_id: str) -> dict:
    with SessionLocal() as session:
        orchestrator = TaskOrchestrator(session, analysis_service=AnalysisService())
        return orchestrator.reanalyze(UUID(task_id))
