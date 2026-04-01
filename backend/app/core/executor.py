from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
import logging
from subprocess import CompletedProcess, TimeoutExpired, run
from typing import Mapping, Sequence

from app.core.config import get_settings

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class CommandResult:
    command: list[str]
    return_code: int
    stdout: str
    stderr: str
    started_at: datetime
    finished_at: datetime

    @property
    def ok(self) -> bool:
        return self.return_code == 0


class CommandExecutor:
    def __init__(self, timeout_sec: int | None = None) -> None:
        settings = get_settings()
        self.timeout_sec = timeout_sec or settings.command_timeout_sec

    def run(
        self,
        command: Sequence[str],
        timeout_sec: int | None = None,
        env: Mapping[str, str] | None = None,
    ) -> CommandResult:
        effective_timeout = timeout_sec or self.timeout_sec
        started_at = datetime.now(UTC)
        logger.info("Executing command: %s", " ".join(command))
        try:
            completed: CompletedProcess[str] = run(
                list(command),
                capture_output=True,
                text=True,
                check=False,
                timeout=effective_timeout,
                env=dict(env) if env else None,
            )
        except FileNotFoundError as exc:
            finished_at = datetime.now(UTC)
            logger.error("Command not found: %s", command[0])
            return CommandResult(
                command=list(command),
                return_code=127,
                stdout="",
                stderr=str(exc),
                started_at=started_at,
                finished_at=finished_at,
            )
        except TimeoutExpired as exc:
            finished_at = datetime.now(UTC)
            logger.warning("Command timed out after %s seconds: %s", effective_timeout, " ".join(command))
            return CommandResult(
                command=list(command),
                return_code=124,
                stdout=exc.stdout or "",
                stderr=exc.stderr or f"Command timed out after {effective_timeout} seconds",
                started_at=started_at,
                finished_at=finished_at,
            )
        finished_at = datetime.now(UTC)
        logger.info("Command finished with return code %s: %s", completed.returncode, " ".join(command))
        return CommandResult(
            command=list(command),
            return_code=completed.returncode,
            stdout=completed.stdout,
            stderr=completed.stderr,
            started_at=started_at,
            finished_at=finished_at,
        )
