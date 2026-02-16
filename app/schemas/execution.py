from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel


class ExecutionReport(BaseModel):
    command: str
    status: str
    detail: str
    data: Optional[dict[str, Any]] = None


class ExecutionReportResponse(BaseModel):
    received: bool
