"""API integration checks for authenticated AI chat wiring."""
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

from AI.exceptions import ConfigurationError
from AI.schemas.orchestrator import AgentOutcome, OrchestratorResponse
from app.api.deps import get_ai_tools_service, get_current_user, get_db
from app.api.v1.endpoints import ai_tools
from app.services.ai_tools_service import AIToolsService


def _authenticated(client, user=None):
    user = user or SimpleNamespace(id=uuid4(), role="STUDENT")
    db = MagicMock()
    db.scalar.return_value = None
    db.scalars.return_value = []
    client.app.dependency_overrides[get_db] = lambda: db
    client.app.dependency_overrides[get_current_user] = lambda: user
    client.app.dependency_overrides[get_ai_tools_service] = lambda: AIToolsService(db, user)
    return user


def _orchestrator_result(*, success=True, response="Answer", agents=None, outcomes=None):
    return OrchestratorResponse(
        success=success,
        response=response,
        routed_agents=agents or [],
        outcomes=outcomes or [],
        request_id="request-test",
    )


def test_ai_chat_requires_authentication(client):
    client.app.dependency_overrides[get_db] = lambda: object()
    response = client.post("/api/v1/ai/chat", json={"message": "Find learning resources"})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_ai_chat_routes_request_and_returns_structured_agent_results(client, monkeypatch):
    user = _authenticated(client)
    captured = {}

    class OrchestratorStub:
        def __init__(self, *, platform_tools):
            captured["actor_id"] = platform_tools._PlatformToolExecutor__service.actor.id

        def run(self, request):
            captured["request"] = request
            return _orchestrator_result(
                response="Career and research suggestions combined.",
                agents=["CareerAgent", "ResearchAgent"],
                outcomes=[AgentOutcome(
                    agent="CareerAgent", success=True,
                    result={"summary": "Career fit."},
                ), AgentOutcome(
                    agent="ResearchAgent", success=True,
                    result={"summary": "Research fit."},
                )],
            )

    monkeypatch.setattr(ai_tools, "Orchestrator", OrchestratorStub)
    response = client.post("/api/v1/ai/chat", json={
        "message": "Suggest a career and matching research opportunities",
        "conversation_context": [{"role": "user", "content": "I study computing."}],
    })
    assert response.status_code == 200, response.text
    body = response.json()
    assert captured["actor_id"] == user.id
    assert captured["request"].query == "Suggest a career and matching research opportunities"
    assert captured["request"].conversation[0].content == "I study computing."
    assert body["selected_agents"] == ["CareerAgent", "ResearchAgent"]
    assert body["answer"] == "Career and research suggestions combined."
    assert body["conversation_id"]
    assert [item["agent"] for item in body["agent_results"]] == ["CareerAgent", "ResearchAgent"]


def test_ai_chat_preserves_partial_agent_failure_results(client, monkeypatch):
    _authenticated(client)

    class OrchestratorStub:
        def __init__(self, *, platform_tools):
            pass

        def run(self, request):
            return _orchestrator_result(
                response="Career results are available; knowledge lookup failed.",
                agents=["CareerAgent", "KnowledgeAgent"],
                outcomes=[AgentOutcome(
                    agent="CareerAgent", success=True, result={"summary": "Career fit."}
                ), AgentOutcome(
                    agent="KnowledgeAgent", success=False,
                    error="KnowledgeAgent could not complete this part (ToolError).",
                )],
            )

    monkeypatch.setattr(ai_tools, "Orchestrator", OrchestratorStub)
    response = client.post("/api/v1/ai/chat", json={"message": "Career and platform knowledge"})
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["agent_results"][1]["success"] is False
    assert body["agent_results"][1]["result"] is None
    assert "failed" in body["answer"]


def test_ai_chat_rejects_conversation_owned_by_another_user(client):
    _authenticated(client)
    response = client.post("/api/v1/ai/chat", json={
        "message": "Continue",
        "conversation_id": str(uuid4()),
    })
    assert response.status_code == 404


def test_ai_chat_rejects_blank_and_extra_request_fields(client):
    _authenticated(client)
    blank = client.post("/api/v1/ai/chat", json={"message": "   "})
    extra = client.post("/api/v1/ai/chat", json={"message": "Hello", "user_id": str(uuid4())})
    assert blank.status_code == 422
    assert extra.status_code == 422


def test_ai_chat_initialization_errors_use_backend_error_envelope(client, monkeypatch):
    _authenticated(client)

    def fail_to_initialize(*, platform_tools):
        raise ConfigurationError("Missing provider credential.")

    monkeypatch.setattr(ai_tools, "Orchestrator", fail_to_initialize)
    response = client.post("/api/v1/ai/chat", json={"message": "Help me plan a career"})
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "service_unavailable"
    assert "credential" not in response.text.lower()
