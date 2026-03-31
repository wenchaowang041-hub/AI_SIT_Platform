from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models import Task
from app.db.schemas import TaskCreate, TaskDetailRead, TaskListItem, TaskReportRead


class TaskService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_task(self, payload: TaskCreate) -> Task:
        task = Task(
            task_name=payload.task_name,
            test_type=payload.test_type,
            target_host=payload.target_host,
            priority=payload.priority,
            scenario_json=payload.scenario,
        )
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def list_tasks(self, limit: int = 50) -> list[TaskListItem]:
        query = select(Task).order_by(Task.created_at.desc()).limit(limit)
        tasks = self.db.execute(query).scalars().all()
        return [TaskListItem.model_validate(task) for task in tasks]

    def get_task_or_404(self, task_id: UUID) -> TaskDetailRead:
        task = self._load_task(task_id)
        return TaskDetailRead.model_validate(task)

    def get_task_report_or_404(self, task_id: UUID) -> TaskReportRead:
        task = self._load_task(task_id)
        return TaskReportRead(
            task_id=task.id,
            status=task.status,
            final_verdict=task.final_verdict,
            final_result_json=task.final_result_json,
            analysis_reports=[report for report in task.analysis_reports],
        )

    def ensure_task_exists(self, task_id: UUID) -> None:
        self._load_task(task_id)

    def _load_task(self, task_id: UUID) -> Task:
        query = (
            select(Task)
            .options(selectinload(Task.steps), selectinload(Task.analysis_reports))
            .where(Task.id == task_id)
        )
        task = self.db.execute(query).scalar_one_or_none()
        if task is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
        return task
