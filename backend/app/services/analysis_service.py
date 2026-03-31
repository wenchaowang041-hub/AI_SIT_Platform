from __future__ import annotations

from typing import Any

from app.core.config import get_settings


class AnalysisService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def analyze(
        self,
        task_meta: dict[str, Any],
        execution_result: dict[str, Any],
        collector_summary: dict[str, Any],
    ) -> dict[str, Any]:
        anomalies: list[dict[str, Any]] = []
        next_actions: list[str] = []
        verdict = "pass"

        fio_result = execution_result.get("result", {})
        read_bw_mib = fio_result.get("read_bw_mib")
        baseline_read_bw_mib = task_meta.get("scenario_json", {}).get("baseline_read_bw_mib")
        if baseline_read_bw_mib and read_bw_mib is not None and read_bw_mib < baseline_read_bw_mib * 0.8:
            verdict = "warning"
            anomalies.append(
                {
                    "type": "performance_drop",
                    "severity": "medium",
                    "evidence": [
                        f"fio read bandwidth {read_bw_mib} MiB/s below baseline {baseline_read_bw_mib} MiB/s",
                    ],
                    "suspected_component": "storage_path",
                }
            )
            next_actions.append("compare fio runtime output with historical baseline")

        warning_temp = task_meta.get("scenario_json", {}).get(
            "sensor_temp_warning_c",
            self.settings.default_sensor_temp_warning_c,
        )
        max_temp = collector_summary.get("max_temperature_c")
        if max_temp is not None and max_temp > warning_temp:
            verdict = "warning" if verdict == "pass" else verdict
            anomalies.append(
                {
                    "type": "temperature_high",
                    "severity": "medium",
                    "evidence": [f"max sensor temperature {max_temp} C exceeded threshold {warning_temp} C"],
                    "suspected_component": "cooling_or_power",
                }
            )
            next_actions.append("check fan health and inlet temperature")

        sel_events = collector_summary.get("new_sel_events", [])
        if any("ecc" in event.lower() or "uncorrectable" in event.lower() for event in sel_events):
            verdict = "fail"
            anomalies.append(
                {
                    "type": "ecc_error",
                    "severity": "high",
                    "evidence": sel_events,
                    "suspected_component": "memory_or_board",
                }
            )
            next_actions.append("inspect memory channels and recent SEL entries")

        if execution_result.get("status") != "success":
            verdict = "fail"
            anomalies.append(
                {
                    "type": "execution_failed",
                    "severity": "high",
                    "evidence": execution_result.get("errors", ["adapter execution failed"]),
                    "suspected_component": execution_result.get("adapter", "unknown"),
                }
            )
            next_actions.append("review raw adapter log in artifacts directory")

        root_cause_candidates = self._build_root_causes(anomalies)
        llm_analysis = self.llm_analyze(
            {
                "task_meta": task_meta,
                "execution_result": execution_result,
                "collector_summary": collector_summary,
            }
        )

        return {
            "verdict": verdict,
            "anomalies": anomalies,
            "root_cause_candidates": root_cause_candidates,
            "next_actions": next_actions or ["no further action"],
            "llm_analysis": llm_analysis,
        }

    def llm_analyze(self, context: dict[str, Any]) -> dict[str, Any]:
        return {
            "enabled": False,
            "provider": None,
            "message": "LLM analysis reserved for future integration via analysis_service.",
            "context_preview": {
                "task_name": context["task_meta"].get("task_name"),
                "status": context["task_meta"].get("status"),
            },
        }

    @staticmethod
    def _build_root_causes(anomalies: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not anomalies:
            return [{"rank": 1, "cause": "no anomaly detected", "confidence": 0.9}]
        return [
            {
                "rank": index,
                "cause": anomaly["suspected_component"],
                "confidence": round(max(0.4, 0.85 - (index * 0.1)), 2),
            }
            for index, anomaly in enumerate(anomalies, start=1)
        ]
