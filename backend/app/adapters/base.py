from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import Any
from uuid import UUID

from app.core.executor import CommandExecutor
from app.services.artifact_service import ArtifactService


class BaseAdapter(ABC):
    name: str

    def __init__(self, artifact_service: ArtifactService | None = None) -> None:
        self.executor = CommandExecutor()
        self.artifact_service = artifact_service or ArtifactService()

    @abstractmethod
    def validate(self, config: dict[str, Any]) -> None:
        raise NotImplementedError

    @abstractmethod
    def build_command(self, config: dict[str, Any]) -> list[str]:
        raise NotImplementedError

    @abstractmethod
    def normalize(self, raw_output: str) -> dict[str, Any]:
        raise NotImplementedError

    def execute(self, config: dict[str, Any]) -> dict[str, Any]:
        self.validate(config)
        command = self.build_command(config)
        task_id = UUID(str(config["task_id"]))
        result = self.executor.run(command)
        raw_output = result.stdout if result.stdout else result.stderr
        raw_log_path = self.artifact_service.write_text(task_id, f"{self.name}.log", raw_output)
        normalized = self.normalize(result.stdout) if result.stdout else {}
        payload = {
            "adapter": self.name,
            "status": "success" if result.ok else "failed",
            "started_at": result.started_at.isoformat(),
            "finished_at": result.finished_at.isoformat(),
            "raw_log_path": raw_log_path,
            "result": normalized,
            "errors": [] if result.ok else [result.stderr.strip() or "command failed"],
            "command": command,
        }
        self.artifact_service.write_json(task_id, f"{self.name}.result.json", payload)
        return payload

    @staticmethod
    def _safe_json_loads(raw_output: str) -> dict[str, Any]:
        if not raw_output.strip():
            return {}
        try:
            return json.loads(raw_output)
        except json.JSONDecodeError:
            return {"raw_output": raw_output}
