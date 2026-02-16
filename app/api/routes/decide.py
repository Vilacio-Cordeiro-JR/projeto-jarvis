from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.settings import Settings
from app.schemas.agent import AgentDecisionResponse, ToolCall
from app.schemas.chat import ChatRequest
from app.services.agent_client import AgentClient

router = APIRouter()


def get_agent_client() -> AgentClient:
    settings = Settings.from_env()
    return AgentClient(settings=settings)


@router.post("/decide", response_model=AgentDecisionResponse)
def decide(request: ChatRequest, client: AgentClient = Depends(get_agent_client)) -> AgentDecisionResponse:
    result = client.decide(request.message)
    if result.tool_call:
        return AgentDecisionResponse(
            reply=None,
            tool_call=ToolCall(name=result.tool_call.name, arguments=result.tool_call.arguments),
        )
    return AgentDecisionResponse(reply=result.reply, tool_call=None)
