from app.services.rule_engine import RuleEngine


class DummySettings:
    default_sensor_temp_warning_c = 85.0
    default_sensor_temp_critical_c = 95.0
    rule_engine_version = "rule-engine.test"


def make_engine() -> RuleEngine:
    return RuleEngine(DummySettings())


def test_rule_engine_passes_clean_result() -> None:
    engine = make_engine()

    result = engine.evaluate(
        task_meta={"task_name": "clean", "status": "done", "scenario_json": {"baseline_read_bw_mib": 100}},
        execution_result={"status": "success", "adapter": "fio", "result": {"read_bw_mib": 100}},
        collector_summary={"max_temperature_c": 60, "new_sel_events": [], "sel_events": []},
    )

    payload = result.to_dict()
    assert payload["verdict"] == "pass"
    assert payload["anomalies"] == []
    assert payload["root_cause_candidates"] == [{"rank": 1, "cause": "no anomaly detected", "confidence": 0.9}]
    assert payload["next_actions"] == ["no further action"]


def test_rule_engine_flags_fio_performance_drop() -> None:
    engine = make_engine()

    result = engine.evaluate(
        task_meta={"task_name": "fio-drop", "status": "done", "scenario_json": {"baseline_read_bw_mib": 1000}},
        execution_result={"status": "success", "adapter": "fio", "result": {"read_bw_mib": 700}},
        collector_summary={"max_temperature_c": 60, "new_sel_events": [], "sel_events": []},
    )

    payload = result.to_dict()
    assert payload["verdict"] == "warning"
    assert payload["anomalies"][0]["type"] == "fio_bandwidth_below_baseline"


def test_rule_engine_flags_sel_correctable_ecc_warning() -> None:
    engine = make_engine()

    result = engine.evaluate(
        task_meta={"task_name": "ecc-warn", "status": "done", "scenario_json": {}},
        execution_result={"status": "success", "adapter": "fio", "result": {}},
        collector_summary={"new_sel_events": ["DIMM0 | Correctable ECC | Asserted"], "sel_events": []},
    )

    payload = result.to_dict()
    assert payload["verdict"] == "warning"
    assert payload["anomalies"][0]["type"] == "sel_correctable_ecc"


def test_rule_engine_flags_sel_uncorrectable_ecc_fail() -> None:
    engine = make_engine()

    result = engine.evaluate(
        task_meta={"task_name": "ecc-fail", "status": "done", "scenario_json": {}},
        execution_result={"status": "success", "adapter": "fio", "result": {}},
        collector_summary={"new_sel_events": ["DIMM1 | Uncorrectable ECC | Asserted"], "sel_events": []},
    )

    payload = result.to_dict()
    assert payload["verdict"] == "fail"
    assert payload["anomalies"][0]["type"] == "sel_uncorrectable_ecc"


def test_rule_engine_flags_temperature_thresholds() -> None:
    engine = make_engine()

    result = engine.evaluate(
        task_meta={
            "task_name": "temp-high",
            "status": "done",
            "scenario_json": {
                "temperature_warning_threshold": 70,
                "temperature_critical_threshold": 80,
            },
        },
        execution_result={"status": "success", "adapter": "fio", "result": {}},
        collector_summary={"max_temperature_c": 82, "new_sel_events": [], "sel_events": []},
    )

    payload = result.to_dict()
    assert payload["verdict"] == "fail"
    assert payload["anomalies"][0]["type"] == "temperature_critical"
