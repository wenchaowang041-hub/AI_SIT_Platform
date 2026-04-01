from __future__ import annotations

import asyncio
import contextlib
from datetime import UTC, datetime
import logging
from typing import Any
from uuid import UUID

from app.adapters.ipmi_adapter import IpmiAdapter
from app.collectors.base import BaseCollector
from app.core.config import get_settings
from app.services.artifact_service import ArtifactService

logger = logging.getLogger(__name__)


class IpmiCollector(BaseCollector):
    def __init__(
        self,
        task_id: UUID,
        scenario: dict[str, Any],
        artifact_service: ArtifactService | None = None,
    ) -> None:
        self.task_id = task_id
        self.scenario = scenario
        self.artifact_service = artifact_service or ArtifactService()
        self.adapter = IpmiAdapter(self.artifact_service)
        self._stop_event = asyncio.Event()
        self._tasks: list[asyncio.Task[Any]] = []
        self._sensor_samples: list[dict[str, Any]] = []
        self._sel_snapshots: list[dict[str, Any]] = []
        self._seen_sel_keys: set[str] = set()
        self._stop_timeout_sec = get_settings().collector_stop_timeout_sec

    async def start(self) -> None:
        collectors = self.scenario.get("collectors", {})
        sensor_interval = int(collectors.get("ipmi_sensor_interval_sec", 10))
        sel_interval = int(collectors.get("ipmi_sel_interval_sec", 30))
        logger.info("Starting IPMI collector sensor_interval=%s sel_interval=%s", sensor_interval, sel_interval)
        self._tasks = [
            asyncio.create_task(self._poll_sensors(sensor_interval), name="ipmi_sensor_collector"),
            asyncio.create_task(self._poll_sel(sel_interval), name="ipmi_sel_collector"),
        ]

    async def stop(self) -> None:
        self._stop_event.set()
        for task in self._tasks:
            task.cancel()
        try:
            await asyncio.wait_for(self._wait_for_tasks(), timeout=self._stop_timeout_sec)
        except asyncio.TimeoutError:
            logger.warning("Collector stop exceeded timeout=%s seconds", self._stop_timeout_sec)
        self.artifact_service.write_json(self.task_id, "ipmi_collector.summary.json", self.summary())
        logger.info("IPMI collector stopped")

    def summary(self) -> dict[str, Any]:
        temperatures = [
            sample["temperature_c"]
            for sample in self._sensor_samples
            if sample.get("temperature_c") is not None
        ]
        return {
            "sensor_samples": self._sensor_samples,
            "sel_events": self._sel_snapshots,
            "new_sel_events": [item["raw"] for item in self._sel_snapshots if item.get("is_new")],
            "max_temperature_c": max(temperatures) if temperatures else None,
        }

    async def _poll_sensors(self, interval_sec: int) -> None:
        while not self._stop_event.is_set():
            result = await asyncio.to_thread(
                self.adapter.execute,
                {"task_id": str(self.task_id), "action": "sdr"},
            )
            self._sensor_samples.append(self._extract_sensor_sample(result))
            await asyncio.sleep(interval_sec)

    async def _poll_sel(self, interval_sec: int) -> None:
        while not self._stop_event.is_set():
            result = await asyncio.to_thread(
                self.adapter.execute,
                {"task_id": str(self.task_id), "action": "sel"},
            )
            self._sel_snapshots.extend(self._extract_sel_events(result))
            await asyncio.sleep(interval_sec)

    def _extract_sensor_sample(self, result: dict[str, Any]) -> dict[str, Any]:
        entries = result.get("result", {}).get("entries", [])
        sample = {"ts": datetime.now(UTC).isoformat(), "temperature_c": None, "entries": entries}
        for entry in entries:
            reading = str(entry.get("reading", ""))
            if "degrees c" in reading.lower():
                try:
                    sample["temperature_c"] = float(reading.split()[0])
                    break
                except ValueError:
                    continue
        return sample

    def _extract_sel_events(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        entries = result.get("result", {}).get("entries", [])
        snapshots: list[dict[str, Any]] = []
        for entry in entries:
            raw = " | ".join(
                str(item)
                for item in [
                    entry.get("name", ""),
                    entry.get("reading", ""),
                    entry.get("status", ""),
                ]
                if item
            ) or str(entry)
            is_new = raw not in self._seen_sel_keys
            self._seen_sel_keys.add(raw)
            snapshots.append({"ts": datetime.now(UTC).isoformat(), "raw": raw, "is_new": is_new})
        return snapshots

    async def _wait_for_tasks(self) -> None:
        for task in self._tasks:
            with contextlib.suppress(asyncio.CancelledError):
                await task
