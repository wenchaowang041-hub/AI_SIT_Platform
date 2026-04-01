from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class RuleEngineResult:
    verdict: str = "pass"
    anomalies: list[dict[str, Any]] = field(default_factory=list)
    root_cause_candidates: list[dict[str, Any]] = field(default_factory=list)
    next_actions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "verdict": self.verdict,
            "anomalies": self.anomalies,
            "root_cause_candidates": self.root_cause_candidates,
            "next_actions": self.next_actions,
        }


class RuleEngine:
    severity_rank: dict[str, int] = {"pass": 0, "warning": 1, "fail": 2}
    dmesg_keywords: dict[str, str] = {
        "AER": "pcie_path",
        "nvme timeout": "nvme_subsystem",
        "IOMMU fault": "iommu_or_dma_path",
    }

    def __init__(self, settings: Any | None = None) -> None:
        self.settings = settings or self._load_settings()
        self.version = self.settings.rule_engine_version

    def evaluate(
        self,
        task_meta: dict[str, Any],
        execution_result: dict[str, Any],
        collector_summary: dict[str, Any],
    ) -> RuleEngineResult:
        result = RuleEngineResult()
        scenario = task_meta.get("scenario_json", {})

        self._evaluate_execution(result, execution_result)
        self._evaluate_fio(result, scenario, execution_result)
        self._evaluate_sel(result, collector_summary)
        self._evaluate_temperature(result, scenario, collector_summary)
        self._evaluate_dmesg(result, collector_summary)

        result.root_cause_candidates = self._build_root_causes(result.anomalies)
        result.next_actions = self._deduplicate(result.next_actions) or ["no further action"]
        return result

    def _evaluate_execution(self, result: RuleEngineResult, execution_result: dict[str, Any]) -> None:
        if execution_result.get("status") == "success":
            return
        self._raise_verdict(result, "fail")
        result.anomalies.append(
            {
                "type": "fio_execution_failed",
                "severity": "high",
                "evidence": execution_result.get("errors", ["adapter execution failed"]),
                "suspected_component": execution_result.get("adapter", "fio"),
            }
        )
        result.next_actions.append("review raw adapter log in artifacts directory")

    def _evaluate_fio(
        self,
        result: RuleEngineResult,
        scenario: dict[str, Any],
        execution_result: dict[str, Any],
    ) -> None:
        fio_result = execution_result.get("result", {})
        baseline_read_bw_mib = scenario.get("baseline_read_bw_mib")
        read_bw_mib = fio_result.get("read_bw_mib")
        if baseline_read_bw_mib is None or read_bw_mib is None:
            return
        if read_bw_mib >= baseline_read_bw_mib * 0.8:
            return
        self._raise_verdict(result, "warning")
        result.anomalies.append(
            {
                "type": "fio_bandwidth_below_baseline",
                "severity": "medium",
                "evidence": [
                    f"fio read bandwidth {read_bw_mib} MiB/s below 80% of baseline {baseline_read_bw_mib} MiB/s",
                ],
                "suspected_component": "storage_path",
            }
        )
        result.next_actions.append("compare fio runtime output with historical baseline")

    def _evaluate_sel(self, result: RuleEngineResult, collector_summary: dict[str, Any]) -> None:
        sel_events = [
            str(event)
            for event in collector_summary.get("new_sel_events", []) + collector_summary.get("sel_events", [])
        ]
        if not sel_events:
            return

        correctable_matches: list[str] = []
        uncorrectable_matches: list[str] = []
        for event in sel_events:
            lowered = event.lower()
            if "uncorrectable ecc" in lowered or re.search(r"\bue\b", lowered):
                uncorrectable_matches.append(event)
                continue
            if "correctable ecc" in lowered or "corrected ecc" in lowered:
                correctable_matches.append(event)

        if correctable_matches:
            self._raise_verdict(result, "warning")
            result.anomalies.append(
                {
                    "type": "sel_correctable_ecc",
                    "severity": "medium",
                    "evidence": correctable_matches,
                    "suspected_component": "memory_or_board",
                }
            )
            result.next_actions.append("review corrected ECC trend and inspect memory health")

        if uncorrectable_matches:
            self._raise_verdict(result, "fail")
            result.anomalies.append(
                {
                    "type": "sel_uncorrectable_ecc",
                    "severity": "high",
                    "evidence": uncorrectable_matches,
                    "suspected_component": "memory_or_board",
                }
            )
            result.next_actions.append("inspect memory channels and recent SEL entries")

    def _evaluate_temperature(
        self,
        result: RuleEngineResult,
        scenario: dict[str, Any],
        collector_summary: dict[str, Any],
    ) -> None:
        warning_threshold = float(
            scenario.get("temperature_warning_threshold", self.settings.default_sensor_temp_warning_c)
        )
        critical_threshold = float(
            scenario.get("temperature_critical_threshold", self.settings.default_sensor_temp_critical_c)
        )
        max_temp = collector_summary.get("max_temperature_c")
        if max_temp is None:
            return

        if max_temp >= critical_threshold:
            self._raise_verdict(result, "fail")
            result.anomalies.append(
                {
                    "type": "temperature_critical",
                    "severity": "high",
                    "evidence": [
                        f"max sensor temperature {max_temp} C exceeded critical threshold {critical_threshold} C",
                    ],
                    "suspected_component": "cooling_or_power",
                }
            )
            result.next_actions.append("reduce workload and inspect thermal path immediately")
            return

        if max_temp >= warning_threshold:
            self._raise_verdict(result, "warning")
            result.anomalies.append(
                {
                    "type": "temperature_warning",
                    "severity": "medium",
                    "evidence": [
                        f"max sensor temperature {max_temp} C exceeded warning threshold {warning_threshold} C",
                    ],
                    "suspected_component": "cooling_or_power",
                }
            )
            result.next_actions.append("check fan health and inlet temperature")

    def _evaluate_dmesg(self, result: RuleEngineResult, collector_summary: dict[str, Any]) -> None:
        dmesg_lines = [str(line) for line in collector_summary.get("dmesg_lines", [])]
        if not dmesg_lines:
            return

        for keyword, component in self.dmesg_keywords.items():
            matches = [line for line in dmesg_lines if keyword.lower() in line.lower()]
            if not matches:
                continue
            self._raise_verdict(result, "fail")
            result.anomalies.append(
                {
                    "type": "dmesg_critical_keyword",
                    "severity": "high",
                    "evidence": matches,
                    "suspected_component": component,
                }
            )
            result.next_actions.append(f"inspect dmesg lines related to {keyword}")

    def _build_root_causes(self, anomalies: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not anomalies:
            return [{"rank": 1, "cause": "no anomaly detected", "confidence": 0.9}]

        candidates: list[dict[str, Any]] = []
        seen_causes: set[str] = set()
        for anomaly in anomalies:
            cause = str(anomaly["suspected_component"])
            if cause in seen_causes:
                continue
            seen_causes.add(cause)
            candidates.append(
                {
                    "rank": len(candidates) + 1,
                    "cause": cause,
                    "confidence": round(max(0.45, 0.85 - (len(candidates) * 0.1)), 2),
                }
            )
        return candidates

    def _raise_verdict(self, result: RuleEngineResult, new_verdict: str) -> None:
        if self.severity_rank[new_verdict] > self.severity_rank[result.verdict]:
            result.verdict = new_verdict

    @staticmethod
    def _deduplicate(items: list[str]) -> list[str]:
        deduplicated: list[str] = []
        seen: set[str] = set()
        for item in items:
            if item in seen:
                continue
            seen.add(item)
            deduplicated.append(item)
        return deduplicated

    @staticmethod
    def _load_settings() -> Any:
        from app.core.config import get_settings

        return get_settings()
