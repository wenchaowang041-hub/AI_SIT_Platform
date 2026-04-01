from __future__ import annotations

import logging
from uuid import UUID

from app.core.celery_app import celery_app
from app.core.config import get_settings
from app.core.context import bind_request_id, bind_task_id, reset_context
from app.core.exceptions import AppError, RecoverableTaskError
from app.db.models import FinalVerdict, Task, TaskStatus
from app.db.session import SessionLocal
from app.services.analysis_service import AnalysisService
from app.services.orchestrator import TaskOrchestrator

logger = logging.getLogger(__name__)
settings = get_settings()


def enqueue_task_run(task_id: UUID) -> None:
    execute_test_task.delay(str(task_id))


def enqueue_task_reanalyze(task_id: UUID) -> None:
    reanalyze_task.delay(str(task_id))


@celery_app.task(
    bind=True,
    name="app.tasks.run_test.execute_test_task",
    max_retries=settings.max_task_retries,
)
def execute_test_task(self, task_id: str) -> dict:
    request_token = bind_request_id(self.request.id or "-")
    task_token = bind_task_id(task_id)
    try:
        with SessionLocal() as session:
            orchestrator = TaskOrchestrator(session)
            try:
                return orchestrator.run(UUID(task_id))
            except RecoverableTaskError as exc:
                _increment_retry_count(session, UUID(task_id))
                logger.warning("Recoverable task error, retry=%s/%s", self.request.retries + 1, self.max_retries)
                if self.request.retries < self.max_retries:
                    raise self.retry(exc=exc, countdown=settings.task_retry_countdown_sec) from exc
                _mark_task_failed(session, UUID(task_id), str(exc))
                raise
            except AppError as exc:
                _mark_task_failed(session, UUID(task_id), exc.message)
                raise
            except Exception as exc:
                _mark_task_failed(session, UUID(task_id), str(exc))
                raise
    finally:
        reset_context(task_token)
        reset_context(request_token)


@celery_app.task(bind=True, name="app.tasks.run_test.reanalyze_task")
def reanalyze_task(self, task_id: str) -> dict:
    request_token = bind_request_id(self.request.id or "-")
    task_token = bind_task_id(task_id)
    try:
        with SessionLocal() as session:
            orchestrator = TaskOrchestrator(session, analysis_service=AnalysisService())
            return orchestrator.reanalyze(UUID(task_id))
    finally:
        reset_context(task_token)
        reset_context(request_token)


def _increment_retry_count(session, task_id: UUID) -> None:
    task = session.get(Task, task_id)
    if task is None:
        return
    task.retry_count += 1
    session.commit()


def _mark_task_failed(session, task_id: UUID, message: str) -> None:
    task = session.get(Task, task_id)
    if task is None:
        return
    task.status = TaskStatus.failed
    task.final_verdict = FinalVerdict.fail
    final_result_json = task.final_result_json or {}
    final_result_json["error"] = message
    task.final_result_json = final_result_json
    session.commit()
