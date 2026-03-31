from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.adapters.fio_adapter import FioAdapter
from app.collectors.ipmi_collector import IpmiCollector
from app.db.models import AnalysisReport, CollectedMetric, FinalVerdict, StepStatus, Task, TaskStatus, TaskStep
from app.services.analysis_service import AnalysisService
from app.services.artifact_service import ArtifactService
from app.services.report_service import ReportService

logger = logging.getLogger(__name__)


class TaskOrchestrator:
    allowed_transitions: dict[TaskStatus, set[TaskStatus]] = {
        TaskStatus.pending: {TaskStatus.running, TaskStatus.failed},
        TaskStatus.running: {TaskStatus.collecting, TaskStatus.failed},
        TaskStatus.collecting: {TaskStatus.analyzing, TaskStatus.failed},
        TaskStatus.analyzing: {TaskStatus.done, TaskStatus.failed},
        TaskStatus.done: set(),
        TaskStatus.failed: set(),
    }

    def __init__(
        self,
        db: Session,
        artifact_service: ArtifactService | None = None,
        analysis_service: AnalysisService | None = None,
        report_service: ReportService | None = None,
    ) -> None:
        self.db = db
        self.artifact_service = artifact_service or ArtifactService()
        self.analysis_service = analysis_service or AnalysisService()
        self.report_service = report_service or ReportService(self.artifact_service)
        self.fio_adapter = FioAdapter(self.artifact_service)

    def run(self, task_id: UUID) -> dict:
        task = self._get_task(task_id)
        collector = IpmiCollector(task_id=task.id, scenario=task.scenario_json, artifact_service=self.artifact_service)
        try:
            self._transition(task, TaskStatus.running)
            self._upsert_step(task.id, "fio_run", "adapter", StepStatus.running)
            execution_result = asyncio.run(self._run_with_collector(task, collector))

            self._complete_step(
                task.id,
                "fio_run",
                StepStatus.done,
                execution_result.get("raw_log_path"),
                execution_result,
            )
            self._transition(task, TaskStatus.collecting)

            collector_summary = collector.summary()
            self._persist_collector_metrics(task.id, collector_summary)

            self._transition(task, TaskStatus.analyzing)
            analysis_result = self.analysis_service.analyze(self._task_meta(task), execution_result, collector_summary)
            report_paths = self.report_service.generate(
                task_id=task.id,
                task_meta=self._task_meta(task),
                execution_result=execution_result,
                collector_summary=collector_summary,
                analysis_result=analysis_result,
            )

            final_result = {
                "task": self._task_meta(task),
                "execution_result": execution_result,
                "collector_summary": collector_summary,
                "analysis_result": analysis_result,
                "report_paths": report_paths,
            }
            if TaskStatus.done not in self.allowed_transitions[task.status]:
                raise ValueError(f"Invalid transition from {task.status} to {TaskStatus.done}")
            task.final_result_json = final_result
            task.final_verdict = self._map_verdict(analysis_result["verdict"])
            task.status = TaskStatus.done
            task.finished_at = datetime.now(UTC)
            self.db.commit()

            self._save_analysis_report(task.id, analysis_result)
            return final_result
        except Exception as exc:
            logger.exception("Task execution failed: %s", exc)
            task.status = TaskStatus.failed
            task.final_verdict = FinalVerdict.fail
            task.final_result_json = {"error": str(exc)}
            task.finished_at = datetime.now(UTC)
            self.db.commit()
            raise

    def reanalyze(self, task_id: UUID) -> dict:
        task = self._get_task(task_id)
        if not task.final_result_json:
            raise ValueError("Task has no existing result to reanalyze")

        execution_result = task.final_result_json.get("execution_result", {})
        collector_summary = task.final_result_json.get("collector_summary", {})

        task.status = TaskStatus.analyzing
        self.db.commit()

        analysis_result = self.analysis_service.analyze(self._task_meta(task), execution_result, collector_summary)
        report_paths = self.report_service.generate(
            task_id=task.id,
            task_meta=self._task_meta(task),
            execution_result=execution_result,
            collector_summary=collector_summary,
            analysis_result=analysis_result,
        )

        task.final_result_json["analysis_result"] = analysis_result
        task.final_result_json["report_paths"] = report_paths
        task.final_verdict = self._map_verdict(analysis_result["verdict"])
        task.status = TaskStatus.done
        task.finished_at = datetime.now(UTC)
        self.db.commit()

        self._save_analysis_report(task.id, analysis_result)
        return task.final_result_json

    async def _run_with_collector(self, task: Task, collector: IpmiCollector) -> dict:
        await collector.start()
        try:
            fio_config = task.scenario_json.get("fio", {})
            return await asyncio.to_thread(
                self.fio_adapter.execute,
                {**fio_config, "task_id": str(task.id)},
            )
        finally:
            await collector.stop()

    def _transition(self, task: Task, target_status: TaskStatus) -> None:
        if target_status not in self.allowed_transitions[task.status]:
            raise ValueError(f"Invalid transition from {task.status} to {target_status}")
        task.status = target_status
        if target_status == TaskStatus.running and task.started_at is None:
            task.started_at = datetime.now(UTC)
        self.db.commit()

    def _upsert_step(self, task_id: UUID, step_name: str, step_type: str, status_value: StepStatus) -> TaskStep:
        step = (
            self.db.query(TaskStep)
            .filter(TaskStep.task_id == task_id, TaskStep.step_name == step_name)
            .one_or_none()
        )
        if step is None:
            step = TaskStep(
                task_id=task_id,
                step_name=step_name,
                step_type=step_type,
                status=status_value,
                started_at=datetime.now(UTC),
            )
            self.db.add(step)
        else:
            step.status = status_value
        self.db.commit()
        self.db.refresh(step)
        return step

    def _complete_step(
        self,
        task_id: UUID,
        step_name: str,
        status_value: StepStatus,
        raw_log_path: str | None,
        result_json: dict,
    ) -> None:
        step = (
            self.db.query(TaskStep)
            .filter(TaskStep.task_id == task_id, TaskStep.step_name == step_name)
            .one()
        )
        step.status = status_value
        step.finished_at = datetime.now(UTC)
        step.raw_log_path = raw_log_path
        step.result_json = result_json
        self.db.commit()

    def _persist_collector_metrics(self, task_id: UUID, collector_summary: dict) -> None:
        for sample in collector_summary.get("sensor_samples", []):
            self.db.add(CollectedMetric(task_id=task_id, source="ipmi_sensor", payload_json=sample))
        for event in collector_summary.get("sel_events", []):
            self.db.add(CollectedMetric(task_id=task_id, source="ipmi_sel", payload_json=event))
        self.db.commit()

    def _save_analysis_report(self, task_id: UUID, analysis_result: dict) -> None:
        self.db.add(
            AnalysisReport(
                task_id=task_id,
                summary_json={
                    "verdict": analysis_result["verdict"],
                    "anomalies": analysis_result["anomalies"],
                    "next_actions": analysis_result["next_actions"],
                },
                root_cause_json={"candidates": analysis_result["root_cause_candidates"]},
                bug_draft_md=self._build_bug_draft(analysis_result),
                model_name="rule-engine",
            )
        )
        self.db.commit()

    @staticmethod
    def _build_bug_draft(analysis_result: dict) -> str:
        lines = [
            "# Bug Draft",
            "",
            f"- Verdict: {analysis_result['verdict']}",
            f"- Anomalies: {len(analysis_result['anomalies'])}",
            "",
            "## Next Actions",
        ]
        lines.extend(f"- {item}" for item in analysis_result["next_actions"])
        return "\n".join(lines)

    @staticmethod
    def _map_verdict(verdict: str) -> FinalVerdict:
        mapping = {
            "pass": FinalVerdict.pass_,
            "fail": FinalVerdict.fail,
            "warning": FinalVerdict.warning,
            "unknown": FinalVerdict.unknown,
        }
        return mapping.get(verdict, FinalVerdict.unknown)

    def _task_meta(self, task: Task) -> dict:
        return {
            "id": str(task.id),
            "task_name": task.task_name,
            "test_type": task.test_type,
            "target_host": task.target_host,
            "status": task.status.value,
            "scenario_json": task.scenario_json,
        }

    def _get_task(self, task_id: UUID) -> Task:
        task = self.db.get(Task, task_id)
        if task is None:
            raise ValueError(f"Task {task_id} not found")
        return task
