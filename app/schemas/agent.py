from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel


class ToolCall(BaseModel):
    name: str
    arguments: dict[str, Any]


class AgentDecisionResponse(BaseModel):
    reply: Optional[str] = None
    tool_call: Optional[ToolCall] = None
