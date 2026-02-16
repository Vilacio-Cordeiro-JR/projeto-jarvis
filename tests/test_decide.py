from __future__ import annotations

from fastapi.testclient import TestClient

from app.api.routes import decide as decide_route
from app.main import app
from app.services.agent_client import AgentResult, ToolCall, _parse_arguments

client = TestClient(app)


class StubAgent:
    def __init__(self, result: AgentResult) -> None:
        self._result = result

    def decide(self, message: str) -> AgentResult:
        return self._result


def test_decide_returns_reply() -> None:
    app.dependency_overrides[decide_route.get_agent_client] = lambda: StubAgent(
        AgentResult(reply="Hello", tool_call=None)
    )
    response = client.post("/decide", json={"message": "Hi"})
    assert response.status_code == 200
    body = response.json()
    assert body["reply"] == "Hello"
    assert body["tool_call"] is None
    app.dependency_overrides.clear()


def test_decide_returns_tool_call() -> None:
    app.dependency_overrides[decide_route.get_agent_client] = lambda: StubAgent(
        AgentResult(reply=None, tool_call=ToolCall(name="system.time", arguments={}))
    )
    response = client.post("/decide", json={"message": "What time is it?"})
    assert response.status_code == 200
    body = response.json()
    assert body["reply"] is None
    assert body["tool_call"]["name"] == "system.time"
    assert body["tool_call"]["arguments"] == {}
    app.dependency_overrides.clear()


def test_parse_arguments_json_string() -> None:
    assert _parse_arguments("{\"name\": \"notepad\"}") == {"name": "notepad"}


def test_parse_arguments_invalid_string() -> None:
    assert _parse_arguments("not-json") == {"raw": "not-json"}
