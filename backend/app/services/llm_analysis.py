from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Protocol


class LLMAnalysisClient(Protocol):
    provider: str
    model: str

    def analyze(self, context: dict[str, Any], prompts: dict[str, str]) -> dict[str, Any]:
        ...


class NoopLLMAnalysisClient:
    provider = "disabled"
    model = "none"

    def analyze(self, context: dict[str, Any], prompts: dict[str, str]) -> dict[str, Any]:
        return {
            "enabled": False,
            "provider": self.provider,
            "model": self.model,
            "status": "disabled",
            "message": "LLM analysis is disabled. Rule engine result is authoritative.",
            "result": {
                "evidence": [],
                "inference": [],
                "unknown": [],
                "bug_ticket_draft": "",
            },
            "context_preview": {
                "task_name": context["task_meta"].get("task_name"),
                "status": context["task_meta"].get("status"),
            },
        }


class MockLLMAnalysisClient:
    provider = "mock"

    def __init__(self, model: str = "mock-llm-v1") -> None:
        self.model = model

    def analyze(self, context: dict[str, Any], prompts: dict[str, str]) -> dict[str, Any]:
        rules_result = context.get("rules_result", {})
        anomalies = rules_result.get("anomalies", [])
        evidence = []
        inference = []
        unknown = []

        for anomaly in anomalies:
            evidence.extend(anomaly.get("evidence", []))
            inference.append(
                {
                    "type": anomaly.get("type"),
                    "suspected_component": anomaly.get("suspected_component"),
                    "severity": anomaly.get("severity"),
                }
            )

        if not anomalies:
            unknown.append("No anomaly from rules engine; deeper semantic reasoning not required.")

        bug_ticket_draft = self._build_bug_ticket(context, rules_result)
        return {
            "enabled": True,
            "provider": self.provider,
            "model": self.model,
            "status": "success",
            "message": "Mock provider generated structured JSON output.",
            "result": {
                "evidence": evidence,
                "inference": inference,
                "unknown": unknown,
                "bug_ticket_draft": bug_ticket_draft,
            },
            "raw_output": json.dumps(
                {
                    "evidence": evidence,
                    "inference": inference,
                    "unknown": unknown,
                    "bug_ticket_draft": bug_ticket_draft,
                },
                ensure_ascii=False,
            ),
            "used_prompts": sorted(prompts.keys()),
        }

    @staticmethod
    def _build_bug_ticket(context: dict[str, Any], rules_result: dict[str, Any]) -> str:
        task_meta = context.get("task_meta", {})
        anomalies = rules_result.get("anomalies", [])
        verdict = rules_result.get("verdict", "unknown")
        lines = [
            f"Title: [{verdict.upper()}] {task_meta.get('task_name', 'unknown-task')}",
            "",
            "Summary:",
            f"- Target Host: {task_meta.get('target_host')}",
            f"- Test Type: {task_meta.get('test_type')}",
            f"- Rule Verdict: {verdict}",
            "",
            "Observed Anomalies:",
        ]
        if anomalies:
            lines.extend(f"- {item.get('type')}: {item.get('suspected_component')}" for item in anomalies)
        else:
            lines.append("- none")
        return "\n".join(lines)


class UnsupportedLLMAnalysisClient:
    def __init__(self, provider: str, model: str, api_key: str | None) -> None:
        self.provider = provider
        self.model = model
        self.api_key = api_key

    def analyze(self, context: dict[str, Any], prompts: dict[str, str]) -> dict[str, Any]:
        if not self.api_key:
            raise RuntimeError(f"LLM provider '{self.provider}' enabled but API key is not configured")
        raise RuntimeError(
            f"LLM provider '{self.provider}' is not implemented in this MVP. Use provider=mock for local development."
        )


def build_llm_client(settings: Any) -> LLMAnalysisClient:
    if not getattr(settings, "enable_llm_analysis", False):
        return NoopLLMAnalysisClient()

    provider = str(getattr(settings, "llm_provider", "mock")).lower()
    model = str(getattr(settings, "llm_model", "mock-llm-v1"))
    if provider == "mock":
        return MockLLMAnalysisClient(model=model)
    return UnsupportedLLMAnalysisClient(
        provider=provider,
        model=model,
        api_key=getattr(settings, "openai_api_key", None),
    )


def load_prompts(prompts_dir: Path) -> dict[str, str]:
    prompt_files = {
        "summary_prompt": prompts_dir / "summary_prompt.txt",
        "rootcause_prompt": prompts_dir / "rootcause_prompt.txt",
        "bugdraft_prompt": prompts_dir / "bugdraft_prompt.txt",
    }
    prompts: dict[str, str] = {}
    for key, path in prompt_files.items():
        try:
            prompts[key] = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            prompts[key] = ""
    return prompts
