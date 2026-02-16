from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.settings import Settings
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.llm_client import LLMClient, create_llm_client

router = APIRouter()


def get_llm_client() -> LLMClient:
    settings = Settings.from_env()
    return create_llm_client(settings=settings)


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, client: LLMClient = Depends(get_llm_client)) -> ChatResponse:
    reply = client.reply(request.message)
    return ChatResponse(reply=reply)
