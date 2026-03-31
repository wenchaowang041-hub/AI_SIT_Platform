from __future__ import annotations

from typing import Any

from app.adapters.base import BaseAdapter


class IpmiAdapter(BaseAdapter):
    name = "ipmitool"

    def validate(self, config: dict[str, Any]) -> None:
        if "task_id" not in config:
            raise ValueError("task_id is required")
        action = config.get("action")
        if action not in {"sel", "sdr"}:
            raise ValueError("action must be one of: sel, sdr")

    def build_command(self, config: dict[str, Any]) -> list[str]:
        action = config["action"]
        if action == "sel":
            return ["ipmitool", "sel", "list"]
        return ["ipmitool", "sdr", "list", "full"]

    def normalize(self, raw_output: str) -> dict[str, Any]:
        lines = [line.strip() for line in raw_output.splitlines() if line.strip()]
        if any("|" in line for line in lines):
            return self._normalize_pipe_rows(lines)
        return {"entries": [{"raw": line} for line in lines]}

    def _normalize_pipe_rows(self, lines: list[str]) -> dict[str, Any]:
        entries: list[dict[str, Any]] = []
        for line in lines:
            parts = [part.strip() for part in line.split("|")]
            if len(parts) >= 3:
                entries.append(
                    {
                        "name": parts[0],
                        "reading": parts[1],
                        "status": parts[2],
                        "details": parts[3:] if len(parts) > 3 else [],
                    }
                )
            else:
                entries.append({"raw": line})
        return {"entries": entries}
