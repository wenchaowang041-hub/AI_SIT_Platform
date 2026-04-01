from __future__ import annotations

from app.services.analysis_service import AnalysisService
from app.services.llm_analysis import MockLLMAnalysisClient


class DummySettings:
    app_name = "test"
    app_version = "0.1.0"
    api_host = "0.0.0.0"
    api_port = 8000
    database_url = "sqlite://"
    redis_url = "redis://localhost:6379/0"
    celery_broker_url = None
    celery_result_backend = None
    artifacts_root = "."
    log_level = "INFO"
    platform_name = "Kunpeng 920"
    os_name = "openEuler"
    default_sensor_temp_warning_c = 85.0
    default_sensor_temp_critical_c = 95.0
    rule_engine_version = "rule-engine.test"
    command_timeout_sec = 10
    enable_llm_analysis = False
    llm_provider = "mock"
    llm_model = "mock-llm-v1"
    openai_api_key = None


class EnabledMockSettings(DummySettings):
    enable_llm_analysis = True


class RaisingLLMClient:
    provider = "mock"
    model = "mock-llm-v1"

    def analyze(self, context, prompts):  # noqa: ANN001
        raise RuntimeError("mock provider failure")


def test_analysis_service_returns_stable_shape_with_llm_disabled(monkeypatch) -> None:
    monkeypatch.setattr("app.services.analysis_service.AnalysisService._load_settings", staticmethod(lambda: DummySettings()))
    service = AnalysisService()

    payload = service.analyze(
        task_meta={"task_name": "fio", "status": "done", "scenario_json": {"baseline_read_bw_mib": 100}},
        execution_result={"status": "success", "adapter": "fio", "result": {"read_bw_mib": 50}},
        collector_summary={"max_temperature_c": 70, "new_sel_events": [], "sel_events": []},
    )

    assert set(payload) == {
        "verdict",
        "anomalies",
        "root_cause_candidates",
        "next_actions",
        "llm_analysis",
    }
    assert payload["verdict"] == "warning"
    assert payload["llm_analysis"]["status"] == "disabled"


def test_analysis_service_uses_mock_provider(monkeypatch) -> None:
    monkeypatch.setattr(
        "app.services.analysis_service.AnalysisService._load_settings",
        staticmethod(lambda: EnabledMockSettings()),
    )
    service = AnalysisService(settings=EnabledMockSettings(), llm_client=MockLLMAnalysisClient("mock-test"))

    payload = service.analyze(
        task_meta={"task_name": "fio", "status": "done", "target_host": "127.0.0.1", "test_type": "storage", "scenario_json": {}},
        execution_result={"status": "success", "adapter": "fio", "result": {"read_bw_mib": 120}},
        collector_summary={"max_temperature_c": 60, "new_sel_events": [], "sel_events": []},
    )

    assert payload["verdict"] == "pass"
    assert payload["llm_analysis"]["status"] == "success"
    assert payload["llm_analysis"]["provider"] == "mock"
    assert "bug_ticket_draft" in payload["llm_analysis"]["result"]


def test_analysis_service_falls_back_when_provider_fails(monkeypatch) -> None:
    monkeypatch.setattr(
        "app.services.analysis_service.AnalysisService._load_settings",
        staticmethod(lambda: EnabledMockSettings()),
    )
    service = AnalysisService(settings=EnabledMockSettings(), llm_client=RaisingLLMClient())

    payload = service.analyze(
        task_meta={"task_name": "fio", "status": "done", "scenario_json": {"baseline_read_bw_mib": 100}},
        execution_result={"status": "success", "adapter": "fio", "result": {"read_bw_mib": 50}},
        collector_summary={"max_temperature_c": 60, "new_sel_events": [], "sel_events": []},
    )

    assert payload["verdict"] == "warning"
    assert payload["llm_analysis"]["status"] == "failed"
    assert payload["llm_analysis"]["error"] == "mock provider failure"
    assert payload["llm_analysis"]["result"]["unknown"] == ["LLM provider failed or is unavailable."]
