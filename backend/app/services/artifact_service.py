from __future__ import annotations

import json
from pathlib import Path
from uuid import UUID

from app.core.config import get_settings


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
        return str(path)

    def write_json(self, task_id: UUID, filename: str, payload: dict) -> str:
        path = self.ensure_task_dir(task_id) / filename
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return str(path)

    def read_text(self, path: str) -> str:
        return Path(path).read_text(encoding="utf-8")
