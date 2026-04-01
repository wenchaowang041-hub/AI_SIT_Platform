from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi import HTTPException
from fastapi.responses import JSONResponse

from app.core.context import get_request_id

logger = logging.getLogger(__name__)


class AppError(Exception):
    def __init__(
        self,
        message: str,
        *,
        code: str = "app_error",
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}


class BusinessError(AppError):
    pass


class SystemError(AppError):
    def __init__(self, message: str, *, code: str = "system_error", details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code=code, status_code=500, details=details)


class NotFoundError(BusinessError):
    def __init__(self, message: str = "Resource not found", details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="not_found", status_code=404, details=details)


class ValidationAppError(BusinessError):
    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="validation_error", status_code=422, details=details)


class RecoverableTaskError(SystemError):
    def __init__(self, message: str, *, code: str = "recoverable_task_error", details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code=code, details=details)


class NonRecoverableTaskError(SystemError):
    def __init__(self, message: str, *, code: str = "non_recoverable_task_error", details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code=code, details=details)


class TaskTimeoutError(RecoverableTaskError):
    def __init__(self, message: str = "Task execution timed out", details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="task_timeout", details=details)


def error_response(
    *,
    code: str,
    message: str,
    status_code: int,
    details: dict[str, Any] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details or {},
                "request_id": get_request_id(),
            }
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        logger.warning("Handled application error: %s", exc.message)
        return error_response(
            code=exc.code,
            message=exc.message,
            status_code=exc.status_code,
            details=exc.details,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        return error_response(
            code="request_validation_error",
            message="Request validation failed",
            status_code=422,
            details={"errors": exc.errors()},
        )

    @app.exception_handler(HTTPException)
    async def handle_http_exception(_: Request, exc: HTTPException) -> JSONResponse:
        return error_response(
            code="http_error",
            message=str(exc.detail),
            status_code=exc.status_code,
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled system error: %s", exc)
        return error_response(
            code="internal_server_error",
            message="Internal server error",
            status_code=500,
        )
