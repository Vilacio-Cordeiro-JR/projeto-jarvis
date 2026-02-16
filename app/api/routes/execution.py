from __future__ import annotations

import logging

from fastapi import APIRouter

from app.schemas.execution import ExecutionReport, ExecutionReportResponse

router = APIRouter()
logger = logging.getLogger("jarvis.execution")


@router.post("/execution/report", response_model=ExecutionReportResponse)
def report_execution(report: ExecutionReport) -> ExecutionReportResponse:
    logger.info(
        "execution.report command=%s status=%s detail=%s",
        report.command,
        report.status,
        report.detail,
    )
    return ExecutionReportResponse(received=True)
