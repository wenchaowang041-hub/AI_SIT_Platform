from __future__ import annotations

import json
from typing import Any
from uuid import UUID

from app.services.artifact_service import ArtifactService


class ReportService:
    def __init__(self, artifact_service: ArtifactService | None = None) -> None:
        self.artifact_service = artifact_service or ArtifactService()

    def generate(
        self,
        task_id: UUID,
        task_meta: dict[str, Any],
        execution_result: dict[str, Any],
        collector_summary: dict[str, Any],
        analysis_result: dict[str, Any],
    ) -> dict[str, str]:
        markdown = self._render_markdown(
            task_meta=task_meta,
            execution_result=execution_result,
            collector_summary=collector_summary,
            analysis_result=analysis_result,
        )
        markdown_path = self.artifact_service.write_text(task_id, "report.md", markdown)
        json_path = self.artifact_service.write_json(
            task_id,
            "report.json",
            {
                "task_meta": task_meta,
                "execution_result": execution_result,
                "collector_summary": collector_summary,
                "analysis_result": analysis_result,
            },
        )
        return {"markdown_path": markdown_path, "json_path": json_path}

    def _render_markdown(
        self,
        task_meta: dict[str, Any],
        execution_result: dict[str, Any],
        collector_summary: dict[str, Any],
        analysis_result: dict[str, Any],
    ) -> str:
        return "\n".join(
            [
                f"# Task Report: {task_meta['task_name']}",
                "",
                f"- Task ID: {task_meta['id']}",
                f"- Target Host: {task_meta['target_host']}",
                f"- Status: {task_meta['status']}",
                f"- Verdict: {analysis_result['verdict']}",
                "",
                "## Execution Result",
                "```json",
                json.dumps(execution_result, indent=2, ensure_ascii=False),
                "```",
                "",
                "## Collector Summary",
                "```json",
                json.dumps(collector_summary, indent=2, ensure_ascii=False),
                "```",
                "",
                "## Analysis Result",
                "```json",
                json.dumps(analysis_result, indent=2, ensure_ascii=False),
                "```",
                "",
                "## Report Service",
                "Future HTML/PDF report rendering will be added here.",
            ]
        )
