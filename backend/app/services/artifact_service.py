from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any
from uuid import UUID

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class ArtifactService:
    def __init__(self) -> None:
        self.root = get_settings().artifacts_root

    def ensure_task_dir(self, task_id: UUID) -> Path:
        task_dir = self.root / str(task_id)
        task_dir.mkdir(parents=True, exist_ok=True)
        return task_dir

    def write_text(self, task_id: UUID, filename: str, content: str) -> str:
        path = self.ensure_task_dir(task_id) / filename
        path.write_text(content, encoding="utf-8")
        logger.info("Artifact written: %s", path)
        return str(path)

    def write_json(self, task_id: UUID, filename: str, payload: dict) -> str:
        path = self.ensure_task_dir(task_id) / filename
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        logger.info("Artifact written: %s", path)
        return str(path)

    def read_text(self, path: str) -> str:
        return Path(path).read_text(encoding="utf-8")

    def list_task_artifacts(self, task_id: UUID) -> list[dict[str, Any]]:
        task_dir = self.ensure_task_dir(task_id)
        artifacts: list[dict[str, Any]] = []
        for path in sorted(task_dir.rglob("*")):
            if not path.is_file():
                continue
            stat = path.stat()
            artifacts.append(
                {
                    "name": path.name,
                    "path": str(path.resolve()),
                    "relative_path": str(path.relative_to(task_dir)),
                    "size_bytes": stat.st_size,
                    "modified_at": stat.st_mtime,
                }
            )
        return artifacts

    def read_json(self, path: str) -> dict[str, Any]:
        return json.loads(Path(path).read_text(encoding="utf-8"))
