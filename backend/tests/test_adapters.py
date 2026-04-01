from __future__ import annotations

import uuid
from datetime import UTC, datetime

from app.adapters.fio_adapter import FioAdapter
from app.adapters.ipmi_adapter import IpmiAdapter
from app.core.executor import CommandResult
from app.services.artifact_service import ArtifactService


class DummySettings:
    def __init__(self, artifacts_root) -> None:
        self.artifacts_root = artifacts_root


def test_fio_adapter_executes_and_normalizes(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr("app.services.artifact_service.get_settings", lambda: DummySettings(tmp_path))
    artifact_service = ArtifactService()
    adapter = FioAdapter(artifact_service)
    task_id = uuid.uuid4()
    captured: dict[str, int | None] = {}

    def fake_run(command, timeout_sec=None, env=None):  # noqa: ANN001
        captured["timeout_sec"] = timeout_sec
        return CommandResult(
            command=list(command),
            return_code=0,
            stdout=(
                '{"jobs":[{"jobname":"job","read":{"iops":1000,"bw":2048,"lat_ns":{"mean":123}},'
                '"write":{"iops":0,"bw":0,"lat_ns":{"mean":0}}}],"fio version":"fio-3.33"}'
            ),
            stderr="",
            started_at=datetime.now(UTC),
            finished_at=datetime.now(UTC),
        )

    monkeypatch.setattr(adapter.executor, "run", fake_run)
    payload = adapter.execute(
        {
            "task_id": str(task_id),
            "filename": "/tmp/fio.img",
            "rw": "randread",
            "bs": "4k",
            "iodepth": 16,
            "numjobs": 1,
            "runtime": 30,
            "timeout_sec": 45,
        }
    )

    assert captured["timeout_sec"] == 45
    assert payload["status"] == "success"
    assert payload["result"]["read_bw_mib"] == 2.0
    assert (tmp_path / str(task_id) / "fio.log").exists()
    assert (tmp_path / str(task_id) / "fio.result.json").exists()


def test_ipmi_adapter_builds_commands_and_normalizes() -> None:
    adapter = IpmiAdapter()
    assert adapter.build_command({"task_id": str(uuid.uuid4()), "action": "sel"}) == ["ipmitool", "sel", "list"]
    assert adapter.build_command({"task_id": str(uuid.uuid4()), "action": "sdr"}) == [
        "ipmitool",
        "sdr",
        "list",
        "full",
    ]

    normalized = adapter.normalize("Temp | 85 degrees C | ok\nFan1 | 1000 RPM | ok")
    assert normalized["entries"][0]["name"] == "Temp"
    assert normalized["entries"][0]["reading"] == "85 degrees C"
