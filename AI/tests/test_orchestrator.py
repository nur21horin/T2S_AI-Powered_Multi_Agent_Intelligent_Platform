"""Routing, aggregation, and failure tests for the multi-agent orchestrator."""
import json

from AI.agents.orchestrator import Orchestrator
from AI.llm import MockLLMProvider
from AI.schemas.orchestrator import ConversationTurn, OrchestratorRequest


class AgentStub:
    agent_description = "test specialist"

    def __init__(self, value="agent result", fail=False):
        self.value = value
        self.fail = fail
        self.calls = []

    def analyze_profile_structured(self, profile):
        return self._call("analyze_profile_structured", profile)

    def generate_tasks(self, **kwargs):
        return self._call("generate_tasks", kwargs)

    def evaluate_submission(self, **kwargs):
        return self._call("evaluate_submission", kwargs)

    def recommend(self, request):
        return self._call("recommend", request)

    def prepare(self, request):
        return self._call("prepare", request)

    def match(self, request):
        return self._call("match", request)

    def answer(self, request):
        return self._call("answer", request)

    def _call(self, method, value):
        self.calls.append((method, value))
        if self.fail:
            raise RuntimeError("private failure detail")
        return {"value": self.value}


def build_orchestrator(monkeypatch, plan, agents, summary=None):
    orchestrator = Orchestrator(
        agents=agents,
        llm_provider=MockLLMProvider(mock_response="{}"),
    )
    results = [json.dumps(plan)]
    if summary is not None:
        results.append(json.dumps({"response": summary}))
    monkeypatch.setattr(orchestrator, "invoke", lambda **kwargs: results.pop(0))
    return orchestrator


def test_orchestrator_routes_single_agent_and_returns_aggregated_response(monkeypatch):
    agents = {name: AgentStub() for name in Orchestrator.AGENT_NAMES}
    orchestrator = build_orchestrator(
        monkeypatch,
        {"agents": ["KnowledgeAgent"], "knowledge_question": "How do I find resources?"},
        agents,
        "Platform resources are currently unavailable.",
    )
    response = orchestrator.run(OrchestratorRequest(query="Find platform resources"))
    assert response.success is True
    assert response.routed_agents == ["KnowledgeAgent"]
    assert response.outcomes[0].result == {"value": "agent result"}
    assert response.response == "Platform resources are currently unavailable."
    assert agents["KnowledgeAgent"].calls[0][0] == "answer"


def test_orchestrator_routes_multiple_agents_and_passes_conversation_context(monkeypatch):
    agents = {name: AgentStub(name) for name in Orchestrator.AGENT_NAMES}
    orchestrator = build_orchestrator(
        monkeypatch,
        {
            "agents": ["ProfileSkillAgent", "CareerAgent"],
            "profile_text": "I study computer science.",
            "career_goal": "Data scientist",
        },
        agents,
        "Profile insights and career recommendations are combined.",
    )
    response = orchestrator.run(OrchestratorRequest(
        query="Review my skills and suggest a career path",
        conversation=[ConversationTurn(role="user", content="I am in year two.")],
    ))
    assert response.success is True
    assert response.routed_agents == ["ProfileSkillAgent", "CareerAgent"]
    assert all(item.success for item in response.outcomes)
    career_request = agents["CareerAgent"].calls[0][1]
    assert career_request.context["conversation"] == "user: I am in year two."
    assert "Profile insights" in response.response
    assert "career recommendations" in response.response


def test_unrelated_query_returns_helpful_no_route_response(monkeypatch):
    agents = {name: AgentStub() for name in Orchestrator.AGENT_NAMES}
    orchestrator = build_orchestrator(monkeypatch, {"agents": []}, agents)
    response = orchestrator.run(OrchestratorRequest(query="What is the weather tomorrow?"))
    assert response.success is False
    assert response.routed_agents == []
    assert "couldn't match" in response.response


def test_agent_failure_does_not_crash_or_discard_successful_agent_results(monkeypatch):
    agents = {name: AgentStub() for name in Orchestrator.AGENT_NAMES}
    agents["KnowledgeAgent"] = AgentStub(fail=True)
    agents["CareerAgent"] = AgentStub("career result")
    orchestrator = build_orchestrator(
        monkeypatch,
        {"agents": ["KnowledgeAgent", "CareerAgent"], "career_goal": "Engineer"},
        agents,
        "Career guidance is available; knowledge lookup failed.",
    )
    response = orchestrator.run(OrchestratorRequest(query="Career and policy question"))
    assert response.success is True
    assert [item.success for item in response.outcomes] == [False, True]
    assert "private failure detail" not in response.outcomes[0].error
    assert "failed" in response.response


def test_all_agent_failures_return_failure_without_aggregation_call(monkeypatch):
    agents = {name: AgentStub(fail=True) for name in Orchestrator.AGENT_NAMES}
    orchestrator = build_orchestrator(
        monkeypatch,
        {"agents": ["ProfileSkillAgent"]},
        agents,
    )
    response = orchestrator.run(OrchestratorRequest(query="Analyze my profile"))
    assert response.success is False
    assert response.outcomes[0].success is False
    assert "couldn't complete" in response.response


def test_invalid_routing_output_is_handled_as_no_crash(monkeypatch):
    agents = {name: AgentStub() for name in Orchestrator.AGENT_NAMES}
    orchestrator = Orchestrator(agents=agents, llm_provider=MockLLMProvider(mock_response="{}"))
    monkeypatch.setattr(orchestrator, "invoke", lambda **kwargs: "not JSON")
    response = orchestrator.run(OrchestratorRequest(query="Analyze my profile"))
    assert response.success is False
    assert response.outcomes == []
    assert "rephrase" in response.response
