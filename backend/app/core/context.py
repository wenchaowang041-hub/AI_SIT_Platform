from __future__ import annotations

from contextvars import ContextVar, Token

request_id_var: ContextVar[str] = ContextVar("request_id", default="-")
task_id_var: ContextVar[str] = ContextVar("task_id", default="-")


def bind_request_id(request_id: str) -> Token[str]:
    return request_id_var.set(request_id)


def bind_task_id(task_id: str) -> Token[str]:
    return task_id_var.set(task_id)


def reset_context(token: Token[str]) -> None:
    token.var.reset(token)


def get_request_id() -> str:
    return request_id_var.get()


def get_task_id() -> str:
    return task_id_var.get()
