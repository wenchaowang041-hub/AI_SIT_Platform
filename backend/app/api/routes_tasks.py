from uuid import UUID

from celery.exceptions import CeleryError
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.schemas import (
    ReanalyzeResponse,
    TaskCreate,
    TaskDetailRead,
    TaskListItem,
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


@router.get("", response_model=list[TaskListItem])
def list_tasks(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db_session),
) -> list[TaskListItem]:
    return TaskService(db).list_tasks(limit=limit)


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
