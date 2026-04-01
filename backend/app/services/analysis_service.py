from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from app.services.llm_analysis import LLMAnalysisClient, build_llm_client, load_prompts
from app.services.rule_engine import RuleEngine

logger = logging.getLogger(__name__)


class AnalysisService:
    def __init__(
        self,
        settings: Any | None = None,
        rule_engine: RuleEngine | None = None,
        llm_client: LLMAnalysisClient | None = None,
    ) -> None:
        self.settings = settings or self._load_settings()
        self.rule_engine = rule_engine or RuleEngine(self.settings)
        self.llm_client = llm_client or build_llm_client(self.settings)
        self.prompts = load_prompts(self._prompts_dir())

    def analyze(
        self,
        task_meta: dict[str, Any],
        execution_result: dict[str, Any],
        collector_summary: dict[str, Any],
    ) -> dict[str, Any]:
        rule_result = self.rule_engine.evaluate(task_meta, execution_result, collector_summary)
        context = self._build_llm_context(
            task_meta=task_meta,
            execution_result=execution_result,
            collector_summary=collector_summary,
            rules_result=rule_result.to_dict(),
        )
        llm_analysis = self._run_llm_analysis(context)
        return {**rule_result.to_dict(), "llm_analysis": llm_analysis}

    def _run_llm_analysis(self, context: dict[str, Any]) -> dict[str, Any]:
        try:
            return self.llm_client.analyze(context, self.prompts)
        except Exception as exc:
            logger.warning("LLM analysis failed, falling back to rule-only result: %s", exc)
            return {
                "enabled": bool(getattr(self.settings, "enable_llm_analysis", False)),
                "provider": getattr(self.llm_client, "provider", "unknown"),
                "model": getattr(self.llm_client, "model", "unknown"),
                "status": "failed",
                "message": "LLM analysis failed. Rule engine result is used as primary output.",
                "error": str(exc),
                "result": {
                    "evidence": [],
                    "inference": [],
                    "unknown": ["LLM provider failed or is unavailable."],
                    "bug_ticket_draft": "",
                },
            }

    def _build_llm_context(
        self,
        *,
        task_meta: dict[str, Any],
        execution_result: dict[str, Any],
        collector_summary: dict[str, Any],
        rules_result: dict[str, Any],
    ) -> dict[str, Any]:
        return {
            "task_meta": task_meta,
            "environment": {
                "platform": getattr(self.settings, "platform_name", "unknown"),
                "os": getattr(self.settings, "os_name", "unknown"),
            },
            "execution_result": execution_result,
            "collector_summary": collector_summary,
            "rules_result": rules_result,
        }

    @staticmethod
    def _prompts_dir() -> Path:
        return Path(__file__).resolve().parents[1] / "prompts"

    @staticmethod
    def _load_settings() -> Any:
        from app.core.config import get_settings

        return get_settings()
