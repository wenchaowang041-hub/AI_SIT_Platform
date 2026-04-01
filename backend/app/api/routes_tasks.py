from datetime import datetime
from uuid import UUID

from celery.exceptions import CeleryError
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.schemas import (
    ReanalyzeResponse,
    TaskArtifactsRead,
    TaskCreate,
    TaskDetailRead,
    TaskListRead,
    TaskReportRead,
)
from app.db.session import get_db_session
from app.services.task_service import TaskService
from app.tasks.run_test import enqueue_task_reanalyze, enqueue_task_run

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.post("", response_model=TaskDetailRead, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreate,
    db: Session = Depends(get_db_session),
) -> TaskDetailRead:
    task_service = TaskService(db)
    task = task_service.create_task(payload)
    try:
        enqueue_task_run(task.id)
    except CeleryError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Task created but queue submission failed: {exc}",
        ) from exc
    return task_service.get_task_or_404(task.id)


@router.get("", response_model=TaskListRead)
def list_tasks(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    status_value: str | None = Query(default=None, alias="status"),
    test_type: str | None = Query(default=None),
    final_verdict: str | None = Query(default=None),
    created_from: datetime | None = Query(default=None),
    created_to: datetime | None = Query(default=None),
    db: Session = Depends(get_db_session),
) -> TaskListRead:
    return TaskService(db).list_tasks(
        page=page,
        page_size=page_size,
        status_value=status_value,
        test_type=test_type,
        final_verdict=final_verdict,
        created_from=created_from,
        created_to=created_to,
    )


@router.get("/{task_id}", response_model=TaskDetailRead)
def get_task(
    task_id: UUID,
    db: Session = Depends(get_db_session),
) -> TaskDetailRead:
    return TaskService(db).get_task_or_404(task_id)


@router.get("/{task_id}/report", response_model=TaskReportRead)
def get_task_report(
    task_id: UUID,
    db: Session = Depends(get_db_session),
) -> TaskReportRead:
    return TaskService(db).get_task_report_or_404(task_id)


@router.get("/{task_id}/artifacts", response_model=TaskArtifactsRead)
def get_task_artifacts(
    task_id: UUID,
    db: Session = Depends(get_db_session),
) -> TaskArtifactsRead:
    return TaskService(db).get_task_artifacts_or_404(task_id)


@router.post("/{task_id}/reanalyze", response_model=ReanalyzeResponse)
def reanalyze_task(
    task_id: UUID,
    db: Session = Depends(get_db_session),
) -> ReanalyzeResponse:
    task_service = TaskService(db)
    task_service.ensure_task_exists(task_id)
    try:
        enqueue_task_reanalyze(task_id)
    except CeleryError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Queue submission failed: {exc}",
        ) from exc
    return ReanalyzeResponse(task_id=task_id, queued=True)
