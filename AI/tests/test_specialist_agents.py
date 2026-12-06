"""Focused tests for platform-backed specialist agents."""
import json
from uuid import UUID

import pytest
from pydantic import ValidationError

from AI.agents import CareerAgent, KnowledgeAgent, ResearchAgent, TeamMatchingAgent
from AI.llm import MockLLMProvider
from AI.schemas.specialists import (
    CareerRequest, KnowledgeRequest, ResearchRequest, TeamMatchingRequest,
)


class FakePlatformTools:
    def __init__(self, results):
        self.results = results
        self.calls = []

    def execute(self, name, arguments=None):
        self.calls.append((name, arguments or {}))
        value = self.results[name]
        if isinstance(value, Exception):
            raise value
        return value


def result(data, explanation=None):
    return {"success": True, "data": data, "explanation": explanation}


def test_career_recommendations_are_whitelisted_against_published_opportunities():
    opportunity_id = UUID("00000000-0000-0000-0000-000000000001")
    unknown_id = UUID("00000000-0000-0000-0000-000000000099")
    tools = FakePlatformTools({
        "get_student_profile": result({
            "user_id": "00000000-0000-0000-0000-000000000050", "role": "STUDENT",
            "profile_type": "student", "profile": {"technical_background": "Web development"},
        }),
        "get_student_skills": result({"skills": ["Python"], "interests": ["AI"]}),
        "get_available_opportunities": result([{
            "id": str(opportunity_id), "title": "Research internship", "description": "AI",
            "opportunity_type": "internship", "organization": "T2S", "application_url": None,
            "deadline": None, "matching_skills": [],
        }]),
    })
    provider = MockLLMProvider(mock_response=json.dumps({
        "summary": "Build on Python for applied AI.", "skill_gaps": ["ML evaluation"],
        "roadmap": ["Study evaluation methods"], "opportunities": [
            {"opportunity_id": str(opportunity_id), "relevance": 0.9, "rationale": "Matches AI interest."},
            {"opportunity_id": str(unknown_id), "relevance": 0.5, "rationale": "Invented record."},
        ],
    }))
    agent = CareerAgent(tools, llm_provider=provider)
    response = agent.recommend(CareerRequest(
        career_goal="AI engineer", user_id=unknown_id, max_opportunities=2
    ))
    assert response.current_skills == ["Python"]
    assert [item.opportunity_id for item in response.opportunities] == [opportunity_id]
    assert response.opportunities[0].relevance is None
    assert "no structured skill-match data" in response.opportunities[0].rationale
    assert "omitted" in response.data_limitations[-1]
    assert [name for name, _ in tools.calls] == [
        "get_student_skills", "get_student_profile", "get_available_opportunities",
    ]
    prompt = provider.get_last_messages()[-1].content
    assert "technical_background" in prompt
    assert "Research internship" in prompt
    assert all("user_id" not in args for _, args in tools.calls)


def test_career_agent_explicitly_reports_empty_opportunity_data():
    tools = FakePlatformTools({
        "get_student_profile": result({"profile_type": "student", "profile": {"department": "Computing"}}),
        "get_student_skills": result({"skills": [], "interests": []}),
        "get_available_opportunities": result([]),
    })
    provider = MockLLMProvider(mock_response=json.dumps({
        "summary": "You are an experienced Kubernetes administrator.",
        "skill_gaps": [], "roadmap": ["Tell me what role you are targeting."], "opportunities": [],
    }))

    response = CareerAgent(tools, llm_provider=provider).recommend(CareerRequest(
        career_goal="I know Next.js, what should I do next?",
        context={"query": "I know Next.js, what should I do next?", "conversation": "user: Help me plan my career"},
    ))

    assert response.current_skills == []
    assert "experienced Kubernetes administrator" not in response.summary
    assert "do not have saved skills or interests" in response.summary
    assert response.opportunities == []
    assert any("No published career opportunities" in note for note in response.data_limitations)
    assert any("No saved skills or interests" in note for note in response.data_limitations)
    prompt = provider.get_last_messages()[-1].content
    assert "Next.js" in prompt
    assert "do not repeat prior roadmap" in prompt


def test_research_outputs_only_real_opportunity_references():
    opportunity_id = UUID("00000000-0000-0000-0000-000000000002")
    unknown_id = UUID("00000000-0000-0000-0000-000000000098")
    tools = FakePlatformTools({
        "get_student_skills": result({"skills": ["statistics"], "interests": ["climate"]}),
        "get_research_projects": result([{
            "id": str(opportunity_id), "title": "Climate Lab", "description": "Published program",
            "opportunity_type": "research", "organization": "University", "deadline": None,
        }]),
    })
    provider = MockLLMProvider(mock_response=json.dumps({
        "summary": "Explore climate data.", "project_ideas": ["Compare rainfall datasets"],
        "preparation": ["Review regression"], "opportunities": [
            {"opportunity_id": str(unknown_id), "rationale": "Not a real record."}
        ],
    }))
    response = ResearchAgent(tools, llm_provider=provider).prepare(ResearchRequest())
    assert response.current_interests == ["climate"]
    assert response.project_ideas == ["Compare rainfall datasets"]
    assert response.opportunities == []
    assert response.data_limitations


def test_team_matching_returns_only_opted_in_tool_candidates():
    candidate_id = UUID("00000000-0000-0000-0000-000000000003")
    unknown_id = UUID("00000000-0000-0000-0000-000000000097")
    tools = FakePlatformTools({
        "get_student_skills": result({"skills": ["Python"], "interests": []}),
        "find_complementary_skills": result([{
            "user_id": str(candidate_id), "department": "Computing",
            "skills": ["Design"], "matching_skills": ["Design"],
        }]),
    })
    provider = MockLLMProvider(mock_response=json.dumps({
        "team_assessment": "Design complements the current skill set.", "candidates": [
            {"user_id": str(candidate_id), "compatibility": 0.8, "rationale": "Has design."},
            {"user_id": str(unknown_id), "compatibility": 1.0, "rationale": "Fabricated."},
        ],
    }))
    response = TeamMatchingAgent(tools, llm_provider=provider).match(
        TeamMatchingRequest(required_skills=["Design"], user_id=unknown_id)
    )
    assert [item.user_id for item in response.candidates] == [candidate_id]
    assert response.candidates[0].matching_skills == ["Design"]
    assert all("user_id" not in args for _, args in tools.calls)


def test_knowledge_agent_falls_back_to_general_answer_without_fabricating_sources():
    tools = FakePlatformTools({
        "semantic_search_resources": result([], "Semantic search is unavailable."),
        "retrieve_knowledge_resources": result([], "Resource persistence is not implemented."),
    })
    provider = MockLLMProvider(mock_response="I cannot verify T2S policy without a published source.")
    response = KnowledgeAgent(tools, llm_provider=provider).answer(
        KnowledgeRequest(question="What is the T2S platform policy?")
    )
    assert response.answered is False
    assert response.sources == []
    assert "cannot verify" in response.answer.lower()
    assert "not implemented" in response.limitation.lower()
    assert "Never invent T2S policies" in provider.get_last_messages()[-1].content
    assert provider.get_call_count() == 1


def test_specialist_input_schemas_reject_extra_fields_and_oversized_queries():
    with pytest.raises(ValidationError):
        CareerRequest(career_goal="x", unexpected="field")
    with pytest.raises(ValidationError):
        KnowledgeRequest(question="x" * 2001)
    with pytest.raises(ValidationError):
        TeamMatchingRequest()


def test_platform_tool_failure_is_not_converted_to_an_empty_result():
    tools = FakePlatformTools({"get_student_skills": RuntimeError("private database detail")})
    agent = CareerAgent(tools, llm_provider=MockLLMProvider(mock_response="{}"))
    from AI.exceptions import ToolError
    with pytest.raises(ToolError) as exc:
        agent.recommend(CareerRequest(career_goal="engineer"))
    assert "private database detail" not in str(exc.value)
