from fastapi.testclient import TestClient

from app.api.routes import chat as chat_route
from app.main import app


class StubLLM:
    def reply(self, _message: str) -> str:
        return "stubbed reply"

client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_chat_without_key_returns_message() -> None:
    app.dependency_overrides[chat_route.get_llm_client] = lambda: StubLLM()
    response = client.post("/chat", json={"message": "Hello"})
    assert response.status_code == 200
    body = response.json()
    assert "reply" in body
    assert body["reply"]
    app.dependency_overrides.clear()
