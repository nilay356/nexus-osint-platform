"""Shared Pydantic schemas: response envelope, pagination, errors."""
from __future__ import annotations

from typing import Any, Generic, Optional, TypeVar
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field


class Meta(BaseModel):
    page: int = 1
    page_size: int = 20
    total: int = 0
    total_pages: int = 0


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Any = None


class Envelope(BaseModel):
    data: Any = None
    meta: dict = Field(default_factory=dict)
    error: Optional[ErrorDetail] = None


class AppError(Exception):
    def __init__(self, status: int, code: str, message: str, details: Any = None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.details = details


def ok(data: Any = None, meta: dict | None = None, status: int = 200) -> JSONResponse:
    return JSONResponse(status_code=status, content={"data": data, "meta": meta or {}, "error": None})


def paginate(items: list, total: int, page: int, page_size: int) -> dict:
    total_pages = max((total + page_size - 1) // page_size, 1) if page_size else 1
    return {"page": page, "page_size": page_size, "total": total, "total_pages": total_pages}


def error_response(exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status,
        content={"data": None, "meta": {}, "error": {"code": exc.code, "message": exc.message, "details": exc.details}},
    )
