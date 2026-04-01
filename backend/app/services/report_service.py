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
        html = self._render_html(
            task_meta=task_meta,
            execution_result=execution_result,
            collector_summary=collector_summary,
            analysis_result=analysis_result,
        )
        markdown_path = self.artifact_service.write_text(task_id, "report.md", markdown)
        html_path = self.artifact_service.write_text(task_id, "report.html", html)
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
        return {"markdown_path": markdown_path, "html_path": html_path, "json_path": json_path}

    def load_report_summary(self, report_paths: dict[str, str]) -> dict[str, Any]:
        markdown_path = report_paths.get("markdown_path")
        html_path = report_paths.get("html_path")
        json_path = report_paths.get("json_path")
        markdown_content = self._safe_read_text(markdown_path)
        html_content = self._safe_read_text(html_path)
        json_payload = self._safe_read_json(json_path)
        return {
            "paths": report_paths,
            "content_summary": {
                "markdown_preview": markdown_content[:500],
                "html_preview": html_content[:500],
                "json_summary": {
                    "task_name": json_payload.get("task_meta", {}).get("task_name"),
                    "verdict": json_payload.get("analysis_result", {}).get("verdict"),
                    "anomaly_count": len(json_payload.get("analysis_result", {}).get("anomalies", [])),
                },
            },
        }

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
                "HTML report is generated alongside this Markdown report.",
            ]
        )

    def _render_html(
        self,
        task_meta: dict[str, Any],
        execution_result: dict[str, Any],
        collector_summary: dict[str, Any],
        analysis_result: dict[str, Any],
    ) -> str:
        fio_result = execution_result.get("result", {})
        sensor_count = len(collector_summary.get("sensor_samples", []))
        sel_count = len(collector_summary.get("sel_events", []))
        anomalies = analysis_result.get("anomalies", [])
        next_actions = analysis_result.get("next_actions", [])
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>AI-SIT Report - {task_meta['task_name']}</title>
  <style>
    body {{ font-family: sans-serif; margin: 24px; color: #1f2937; background: #f8fafc; }}
    .card {{ background: #ffffff; border: 1px solid #dbe4ee; border-radius: 10px; padding: 16px; margin-bottom: 16px; }}
    h1, h2 {{ margin-top: 0; }}
    table {{ width: 100%; border-collapse: collapse; }}
    th, td {{ text-align: left; padding: 8px; border-bottom: 1px solid #e5e7eb; }}
    code, pre {{ background: #f1f5f9; border-radius: 6px; }}
    pre {{ padding: 12px; overflow-x: auto; }}
    .verdict-pass {{ color: #166534; }}
    .verdict-warning {{ color: #92400e; }}
    .verdict-fail {{ color: #991b1b; }}
  </style>
</head>
<body>
  <h1>AI-SIT Report</h1>
  <div class="card">
    <h2>Test Information</h2>
    <table>
      <tr><th>Task ID</th><td>{task_meta['id']}</td></tr>
      <tr><th>Task Name</th><td>{task_meta['task_name']}</td></tr>
      <tr><th>Target Host</th><td>{task_meta['target_host']}</td></tr>
      <tr><th>Status</th><td>{task_meta['status']}</td></tr>
      <tr><th>Verdict</th><td class="verdict-{analysis_result['verdict']}">{analysis_result['verdict']}</td></tr>
    </table>
  </div>
  <div class="card">
    <h2>fio Result</h2>
    <pre>{json.dumps(fio_result, indent=2, ensure_ascii=False)}</pre>
  </div>
  <div class="card">
    <h2>Sensor Summary</h2>
    <table>
      <tr><th>Sample Count</th><td>{sensor_count}</td></tr>
      <tr><th>Max Temperature</th><td>{collector_summary.get('max_temperature_c')}</td></tr>
    </table>
  </div>
  <div class="card">
    <h2>SEL Summary</h2>
    <table>
      <tr><th>SEL Event Count</th><td>{sel_count}</td></tr>
      <tr><th>New SEL Events</th><td>{len(collector_summary.get('new_sel_events', []))}</td></tr>
    </table>
    <pre>{json.dumps(collector_summary.get('new_sel_events', []), indent=2, ensure_ascii=False)}</pre>
  </div>
  <div class="card">
    <h2>AI / Rule Analysis</h2>
    <pre>{json.dumps(anomalies, indent=2, ensure_ascii=False)}</pre>
  </div>
  <div class="card">
    <h2>Final Verdict</h2>
    <p class="verdict-{analysis_result['verdict']}"><strong>{analysis_result['verdict']}</strong></p>
  </div>
  <div class="card">
    <h2>Next Actions</h2>
    <ul>
      {''.join(f'<li>{action}</li>' for action in next_actions)}
    </ul>
  </div>
</body>
</html>"""

    def _safe_read_text(self, path: str | None) -> str:
        if not path:
            return ""
        try:
            return self.artifact_service.read_text(path)
        except FileNotFoundError:
            return ""

    def _safe_read_json(self, path: str | None) -> dict[str, Any]:
        if not path:
            return {}
        try:
            return self.artifact_service.read_json(path)
        except FileNotFoundError:
            return {}
