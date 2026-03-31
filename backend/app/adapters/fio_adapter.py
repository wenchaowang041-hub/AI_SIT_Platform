from __future__ import annotations

from typing import Any

from app.adapters.base import BaseAdapter


class FioAdapter(BaseAdapter):
    name = "fio"

    def validate(self, config: dict[str, Any]) -> None:
        required_keys = ["filename", "rw", "bs", "iodepth", "numjobs", "runtime", "task_id"]
        missing = [key for key in required_keys if key not in config]
        if missing:
            raise ValueError(f"Missing fio config keys: {missing}")

    def build_command(self, config: dict[str, Any]) -> list[str]:
        return [
            "fio",
            "--name=ai_sit_job",
            f"--filename={config['filename']}",
            f"--rw={config['rw']}",
            f"--bs={config['bs']}",
            f"--iodepth={config['iodepth']}",
            f"--numjobs={config['numjobs']}",
            f"--runtime={config['runtime']}",
            "--time_based=1",
            "--direct=1",
            "--group_reporting=1",
            "--output-format=json",
        ]

    def normalize(self, raw_output: str) -> dict[str, Any]:
        payload = self._safe_json_loads(raw_output)
        jobs = payload.get("jobs", [])
        if not jobs:
            return {"raw_output": raw_output}
        job = jobs[0]
        read = job.get("read", {})
        write = job.get("write", {})
        return {
            "job_name": job.get("jobname"),
            "read_iops": round(float(read.get("iops", 0)), 2),
            "read_bw_mib": round(float(read.get("bw", 0)) / 1024, 2),
            "read_lat_ns_mean": read.get("lat_ns", {}).get("mean"),
            "write_iops": round(float(write.get("iops", 0)), 2),
            "write_bw_mib": round(float(write.get("bw", 0)) / 1024, 2),
            "write_lat_ns_mean": write.get("lat_ns", {}).get("mean"),
            "fio_version": payload.get("fio version"),
        }
