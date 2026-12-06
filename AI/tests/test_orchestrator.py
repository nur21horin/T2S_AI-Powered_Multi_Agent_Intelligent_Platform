"""Routing, aggregation, and failure tests for the multi-agent orchestrator."""
import json

import pytest

from AI.agents.orchestrator import Orchestrator
from AI.exceptions import LLMProviderError, ToolError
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

    def assist(self, request):
        return self._call("assist", request)

    def _call(self, method, value):
        self.calls.append((method, value))
        if isinstance(self.fail, Exception):
            raise self.fail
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
    monkeypatch.setattr(
        orchestrator,
        "invoke",
        lambda **_kwargs: json.dumps({"response": "Platform resources are currently unavailable."}),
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


def test_unmatched_general_question_goes_directly_to_groq(monkeypatch):
    agents = {name: AgentStub() for name in Orchestrator.AGENT_NAMES}
    orchestrator = build_orchestrator(monkeypatch, {"agents": []}, agents)
    calls = []

    def invoke(**kwargs):
        calls.append(kwargs)
        return "Quantum entanglement links the outcomes of measurements on separate particles."

    monkeypatch.setattr(orchestrator, "invoke", invoke)
    response = orchestrator.run(OrchestratorRequest(query="What is quantum entanglement?"))
    assert response.success is True
    assert response.routed_agents == []
    assert "measurements" in response.response
    assert len(calls) == 1
    assert "Never invent user skills" in calls[0]["system_prompt"]
    assert all(not agent.calls for agent in agents.values())


def test_platform_tool_failure_falls_back_to_general_guidance(monkeypatch):
    agents = {name: AgentStub() for name in Orchestrator.AGENT_NAMES}
    agents["CareerAgent"] = AgentStub(fail=ToolError(
        "Career records are unavailable.", tool_name="get_student_skills"
    ))
    orchestrator = build_orchestrator(monkeypatch, {"agents": []}, agents)
    calls = []

    def invoke(**kwargs):
        calls.append(kwargs)
        return "I can offer general guidance, but I cannot verify your saved profile data right now."

    monkeypatch.setattr(orchestrator, "invoke", invoke)
    response = orchestrator.run(OrchestratorRequest(query="Help me plan my career"))

    assert response.success is True
    assert response.routed_agents == ["CareerAgent"]
    assert response.outcomes[0].success is False
    assert "cannot verify your saved profile data" in response.response
    assert len(calls) == 1
    assert "platform data lookup was unavailable" in calls[0]["system_prompt"]


@pytest.mark.parametrize(("query", "agent_name"), [
    ("Help me plan my career", "CareerAgent"),
    ("How can I become a Data Scientist?", "CareerAgent"),
    ("Suggest jobs based on my skills", "CareerAgent"),
    ("Find research opportunities for me", "ResearchAgent"),
    ("Create a weekly learning plan", "TaskAgent"),
    ("Analyze my skills", "ProfileSkillAgent"),
    ("Help me find teammates", "TeamMatchingAgent"),
    ("Find learning resources", "StudentAgent"),
    ("Explain binary search step by step", "StudentAgent"),
    ("What assignments do I have this week?", "StudentAgent"),
    ("Set a reminder for 2027-01-01T10:00:00+06:00", "StudentAgent"),
    ("Show the platform documentation", "KnowledgeAgent"),
])
def test_empty_model_route_recovers_supported_natural_language_intent(
    monkeypatch, query, agent_name
):
    agents = {name: AgentStub() for name in Orchestrator.AGENT_NAMES}
    orchestrator = build_orchestrator(
        monkeypatch, {"agents": []}, agents, "The selected specialist completed the request."
    )

    response = orchestrator.run(OrchestratorRequest(query=query))

    assert response.success is True
    assert response.routed_agents == [agent_name]
    assert response.outcomes[0].agent == agent_name
    assert response.outcomes[0].success is True


def test_conversational_follow_up_inherits_the_previous_user_intent(monkeypatch):
    agents = {name: AgentStub() for name in Orchestrator.AGENT_NAMES}
    orchestrator = build_orchestrator(
        monkeypatch, {"agents": []}, agents, "Career guidance is available."
    )

    response = orchestrator.run(OrchestratorRequest(
        query="What skills should I build?",
        conversation=[ConversationTurn(
            role="user", content="I want to plan a career in data science."
        )],
    ))

    assert response.routed_agents == ["CareerAgent"]
    assert agents["CareerAgent"].calls[0][0] == "recommend"


@pytest.mark.parametrize("query", ["Hi", "Hello", "Hey", "Good morning"])
def test_greetings_are_natural_and_do_not_invoke_specialists(monkeypatch, query):
    agents = {name: AgentStub() for name in Orchestrator.AGENT_NAMES}
    orchestrator = build_orchestrator(monkeypatch, {"agents": ["CareerAgent"]}, agents)

    response = orchestrator.run(OrchestratorRequest(query=query))

    assert response.success is True
    assert response.routed_agents == []
    assert "Hi!" in response.response
    assert all(not agent.calls for agent in agents.values())


def test_greeting_after_career_response_does_not_drop_conversation_or_route(monkeypatch):
    agents = {name: AgentStub() for name in Orchestrator.AGENT_NAMES}
    orchestrator = build_orchestrator(monkeypatch, {"agents": []}, agents)

    response = orchestrator.run(OrchestratorRequest(
        query="Hi",
        conversation=[
            ConversationTurn(role="user", content="Help me plan my career"),
            ConversationTurn(role="assistant", content="Let's plan your next steps."),
        ],
    ))

    assert response.success is True
    assert response.routed_agents == []
    assert not any(agent.calls for agent in agents.values())


def test_career_follow_up_about_known_nextjs_routes_to_career_and_keeps_latest_message(monkeypatch):
    agents = {name: AgentStub() for name in Orchestrator.AGENT_NAMES}
    orchestrator = build_orchestrator(monkeypatch, {"agents": []}, agents, "A specific next step.")

    response = orchestrator.run(OrchestratorRequest(
        query="I know Next.js, what should I do next?",
        conversation=[ConversationTurn(role="user", content="Help me plan my career")],
    ))

    assert response.routed_agents == ["CareerAgent"]
    career_request = agents["CareerAgent"].calls[0][1]
    assert career_request.career_goal == "I know Next.js, what should I do next?"
    assert career_request.context["query"] == "I know Next.js, what should I do next?"


@pytest.mark.parametrize("query", [
    "No, you are wrong.",
    "That's not what I meant.",
    "You misunderstood me.",
    "I already know Next.js.",
    "Explain that again.",
    "What should I learn after this?",
])
def test_career_corrections_and_contextual_follow_ups_continue_prior_career_turn(monkeypatch, query):
    agents = {name: AgentStub() for name in Orchestrator.AGENT_NAMES}
    orchestrator = build_orchestrator(monkeypatch, {"agents": []}, agents, "Let's adjust the advice.")

    response = orchestrator.run(OrchestratorRequest(
        query=query,
        conversation=[
            ConversationTurn(role="user", content="Help me plan my career"),
            ConversationTurn(role="assistant", content="Here is a general career roadmap."),
        ],
    ))

    assert response.routed_agents == ["CareerAgent"]
    assert agents["CareerAgent"].calls[0][0] == "recommend"


def test_contextual_career_follow_up_overrides_incorrect_llm_route(monkeypatch):
    agents = {name: AgentStub() for name in Orchestrator.AGENT_NAMES}
    orchestrator = build_orchestrator(
        monkeypatch, {"agents": ["TaskAgent"]}, agents, "Career next steps."
    )

    response = orchestrator.run(OrchestratorRequest(
        query="What should I learn after this?",
        conversation=[ConversationTurn(role="user", content="Help me plan my career")],
    ))

    assert response.routed_agents == ["CareerAgent"]
    assert not agents["TaskAgent"].calls
    assert agents["CareerAgent"].calls


def test_ambiguous_correction_asks_for_clarification_without_no_specialist_error(monkeypatch):
    agents = {name: AgentStub() for name in Orchestrator.AGENT_NAMES}
    orchestrator = build_orchestrator(monkeypatch, {"agents": []}, agents)

    response = orchestrator.run(OrchestratorRequest(query="No, you are wrong."))

    assert response.success is True
    assert response.routed_agents == []
    assert "what part should i correct" in response.response.lower()
    assert not any(agent.calls for agent in agents.values())


def test_acknowledgements_and_thanks_are_handled_without_specialists(monkeypatch):
    agents = {name: AgentStub() for name in Orchestrator.AGENT_NAMES}
    orchestrator = build_orchestrator(monkeypatch, {"agents": ["KnowledgeAgent"]}, agents)

    response = orchestrator.run(OrchestratorRequest(query="Thanks!"))

    assert response.success is True
    assert response.routed_agents == []
    assert "welcome" in response.response.lower()
    assert not any(agent.calls for agent in agents.values())


def test_six_existing_specialists_and_student_agent_are_registered():
    assert set(Orchestrator.AGENT_NAMES) == {
        "ProfileSkillAgent", "TaskAgent", "CareerAgent", "ResearchAgent",
        "TeamMatchingAgent", "KnowledgeAgent", "StudentAgent",
    }


def test_student_follow_up_uses_student_specialist_and_infers_operation(monkeypatch):
    agents = {name: AgentStub() for name in Orchestrator.AGENT_NAMES}
    orchestrator = build_orchestrator(
        monkeypatch,
        {"agents": ["StudentAgent"]},
        agents,
        "I found no verified course links.",
    )
    response = orchestrator.run(OrchestratorRequest(
        query="Find free DSA courses",
        conversation=[ConversationTurn(role="user", content="I am studying computer science.")],
    ))
    assert response.routed_agents == ["StudentAgent"]
    request = agents["StudentAgent"].calls[0][1]
    assert request.operation == "resources"
    assert request.conversation[0]["content"] == "I am studying computer science."


def test_student_current_message_can_supply_skill_context_without_history(monkeypatch):
    agents = {name: AgentStub() for name in Orchestrator.AGENT_NAMES}
    orchestrator = build_orchestrator(
        monkeypatch, {"agents": []}, agents, "I’ll suggest an appropriate next step."
    )
    response = orchestrator.run(OrchestratorRequest(
        query="I know Next.js, what should I do next?",
    ))
    assert response.routed_agents == ["StudentAgent"]
    assert agents["StudentAgent"].calls[0][1].operation == "next_step"


def test_multi_intent_fallback_routes_to_each_relevant_specialist(monkeypatch):
    agents = {name: AgentStub() for name in Orchestrator.AGENT_NAMES}
    orchestrator = build_orchestrator(
        monkeypatch, {"agents": []}, agents, "Career and research guidance are available."
    )

    response = orchestrator.run(OrchestratorRequest(
        query="Help me plan my career and find research opportunities."
    ))

    assert response.routed_agents == ["CareerAgent", "ResearchAgent"]
    assert all(item.success for item in response.outcomes)


def test_rate_limit_during_direct_general_response_returns_safe_message(monkeypatch):
    agents = {name: AgentStub() for name in Orchestrator.AGENT_NAMES}
    orchestrator = Orchestrator(agents=agents, llm_provider=MockLLMProvider(mock_response="{}"))
    monkeypatch.setattr(orchestrator, "invoke", lambda **_kwargs: (_ for _ in ()).throw(
        LLMProviderError("The AI service is temporarily rate-limited. Please try again shortly.",
                         provider="GroqProvider", details={"rate_limited": True})
    ))

    response = orchestrator.run(OrchestratorRequest(query="Tell me about quantum entanglement"))

    assert response.success is False
    assert response.routed_agents == []
    assert "temporarily rate-limited" in response.response
    assert not any(agent.calls for agent in agents.values())


def test_rate_limit_during_specialist_stops_remaining_agent_and_summary_calls(monkeypatch):
    agents = {name: AgentStub() for name in Orchestrator.AGENT_NAMES}
    agents["CareerAgent"] = AgentStub(fail=True)
    orchestrator = build_orchestrator(
        monkeypatch,
        {"agents": ["CareerAgent", "ResearchAgent"]},
        agents,
    )
    original_dispatch = orchestrator._dispatch

    def dispatch(name, request, plan, context):
        if name == "CareerAgent":
            raise LLMProviderError(
                "The AI service is temporarily rate-limited. Please try again in about 4 seconds.",
                provider="GroqProvider", details={"rate_limited": True, "retry_after_seconds": 4},
            )
        return original_dispatch(name, request, plan, context)

    monkeypatch.setattr(orchestrator, "_dispatch", dispatch)
    calls = []
    route_response = '{"agents": ["CareerAgent", "ResearchAgent"]}'

    def routing_only_invoke(**kwargs):
        calls.append(kwargs)
        return route_response

    monkeypatch.setattr(orchestrator, "invoke", routing_only_invoke)

    response = orchestrator.run(OrchestratorRequest(query="Career guidance and research opportunities"))

    assert response.success is False
    assert "try again in about 4 seconds" in response.response
    assert len(response.outcomes) == 1
    assert not agents["ResearchAgent"].calls
    assert len(calls) == 1  # Routing only; no specialist or summary model call follows.


def test_rate_limit_during_final_summary_returns_friendly_partial_result(monkeypatch):
    agents = {name: AgentStub() for name in Orchestrator.AGENT_NAMES}
    orchestrator = Orchestrator(agents=agents, llm_provider=MockLLMProvider(mock_response="{}"))
    calls = [
        LLMProviderError("The AI service is temporarily rate-limited. Please try again shortly.",
                         provider="GroqProvider", details={"rate_limited": True}),
    ]

    def invoke(**kwargs):
        item = calls.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    monkeypatch.setattr(orchestrator, "invoke", invoke)

    response = orchestrator.run(OrchestratorRequest(query="Help me plan my career"))

    assert response.success is True
    assert "rate-limited while preparing" in response.response
    assert response.outcomes[0].success is True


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


def test_invalid_routing_output_recovers_a_supported_intent(monkeypatch):
    agents = {name: AgentStub() for name in Orchestrator.AGENT_NAMES}
    orchestrator = Orchestrator(agents=agents, llm_provider=MockLLMProvider(mock_response="{}"))
    results = ["not JSON", "{\"response\": \"Profile analysis is available.\"}"]
    monkeypatch.setattr(orchestrator, "invoke", lambda **kwargs: results.pop(0))
    response = orchestrator.run(OrchestratorRequest(query="Analyze my profile"))
    assert response.success is True
    assert response.routed_agents == ["ProfileSkillAgent"]
    assert response.outcomes[0].success is True
