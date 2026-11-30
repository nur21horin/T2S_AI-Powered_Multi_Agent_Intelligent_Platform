import json
from datetime import UTC, datetime, timedelta

import pytest

from AI.agents.student_agent import StudentAgent
from AI.exceptions import ToolError
from AI.llm import MockLLMProvider
from AI.schemas.student import StudentRequest


class ToolStub:
    def __init__(self, data=None, explanation=None):
        self.data = data or {}
        self.explanation = explanation
        self.calls = []

    def execute(self, name, arguments=None):
        self.calls.append((name, arguments or {}))
        explanation = self.explanation.get(name) if isinstance(self.explanation, dict) else self.explanation
        return {"success": True, "data": self.data.get(name, []), "explanation": explanation}


def test_student_agent_tutors_without_fabricating_platform_context():
    provider = MockLLMProvider(mock_response=json.dumps({
        "answer": "Binary search halves a sorted search range at each step. Its time complexity is O(log n).",
        "follow_up": "Would you like a practice example?",
    }))
    tools = ToolStub()
    answer = StudentAgent(tools, llm_provider=provider).assist(StudentRequest(
        query="Explain binary search step by step",
        operation="tutor",
    ))
    assert "O(log n)" in answer.answer
    assert tools.calls == []


def test_student_agent_uses_only_authenticated_profile_and_skill_tool_evidence():
    provider = MockLLMProvider(mock_response=json.dumps({
        "answer": "Since Python is in your saved skills and Data Science is your saved interest, start with Pandas.",
        "follow_up": None,
    }))
    tools = ToolStub({
        "get_student_profile": {"user_id": "private-id", "role": "STUDENT", "profile_type": "student", "profile": {"learning_goals": "Data Science"}},
        "get_student_skills": {"skills": ["Python"], "interests": ["Data Science"]},
    })
    agent = StudentAgent(tools, llm_provider=provider)
    answer = agent.assist(StudentRequest(query="What should I learn next?", operation="next_step"))
    assert {call[0] for call in tools.calls} == {
        "get_student_profile", "get_student_skills", "get_student_progress",
    }
    user_prompt = provider.get_last_messages()[-1].content
    assert "Python" in user_prompt and "Data Science" in user_prompt
    assert "private-id" not in user_prompt
    assert "Pandas" in answer.answer


def test_student_agent_does_not_invent_resources_when_search_is_unavailable():
    tools = ToolStub({
        "get_student_profile": {"profile_type": "student", "profile": {}},
        "get_student_skills": {"skills": [], "interests": []},
        "search_learning_resources": [],
    }, explanation={"search_learning_resources": "TAVILY_API_KEY is not configured."})
    answer = StudentAgent(tools, llm_provider=MockLLMProvider()).assist(StudentRequest(
        query="Find free DSA courses", operation="resources",
    ))
    assert answer.evidence["learning_resources"] == []
    assert "won’t invent" in answer.answer
    assert answer.limitations == ["TAVILY_API_KEY is not configured."]


def test_student_agent_never_claims_unavailable_schedule_or_reminder():
    agent = StudentAgent(ToolStub(), llm_provider=MockLLMProvider())
    schedule = agent.assist(StudentRequest(query="What are my classes tomorrow?", operation="schedule"))
    reminder = agent.assist(StudentRequest(query="Remind me to study", operation="reminder"))
    assert "does not currently store class schedules" in schedule.answer
    assert reminder.reminder_created is False
    assert "I scheduled" not in reminder.answer


def test_student_agent_formats_real_assignment_records_and_deadlines():
    tools = ToolStub({"get_assigned_tasks": [
        {"title": "Binary tree exercise", "due_at": "2035-04-06T12:00:00+00:00", "submission_status": None},
    ]}, explanation="Tasks come from active room membership.")
    answer = StudentAgent(tools, llm_provider=MockLLMProvider()).assist(StudentRequest(
        query="What assignments do I have?", operation="assignments",
    ))
    assert "Binary tree exercise" in answer.answer
    assert "2035-04-06 12:00 UTC" in answer.answer
    assert "not submitted" in answer.answer


def test_student_agent_asks_for_missing_profile_context_instead_of_claiming_skills():
    provider = MockLLMProvider(mock_response=json.dumps({
        "answer": "I don’t have saved skills or interests for you yet. What subject or goal would you like to focus on?",
        "follow_up": "What do you already know?",
    }))
    tools = ToolStub({
        "get_student_profile": {"profile_type": "student", "profile": {}},
        "get_student_skills": {"skills": [], "interests": []},
    })
    answer = StudentAgent(tools, llm_provider=provider).assist(StudentRequest(
        query="Create a personalized learning roadmap", operation="roadmap",
    ))
    assert "don’t have saved skills" in answer.answer
    assert "skills" in provider.get_last_messages()[-1].content


def test_student_agent_does_not_report_a_reminder_without_successful_tool_result():
    class FailedReminderTools(ToolStub):
        def execute(self, name, arguments=None):
            if name == "create_learning_reminder":
                return {"success": False, "error": {"code": "invalid_reminder_time", "message": "Reminder time must be in the future."}}
            return super().execute(name, arguments)

    iso_future = (datetime.now(UTC) + timedelta(days=2)).isoformat(timespec="minutes")
    tools = FailedReminderTools()
    agent = StudentAgent(tools, llm_provider=MockLLMProvider())
    request = StudentRequest(
        query=f"Remind me to review notes at {iso_future} Asia/Dhaka",
        operation="reminder",
    )
    with pytest.raises(ToolError, match="Reminder time must be in the future"):
        agent.assist(request)
