"""Routes requests across the existing T2S specialist agents and aggregates results."""
from __future__ import annotations

import json
import uuid
from enum import Enum
from typing import Any, Mapping

from pydantic import BaseModel, ConfigDict, Field, ValidationError as PydanticValidationError

from AI.agents.base import BaseAgent
from AI.agents.career_agent import CareerAgent
from AI.agents.knowledge_agent import KnowledgeAgent
from AI.agents.profile_skill_agent import ProfileSkillAgent
from AI.agents.research_agent import ResearchAgent
from AI.agents.task_agent import TaskAgent
from AI.agents.team_matcing_agent import TeamMatchingAgent
from AI.exceptions import AgentError
from AI.schemas.base import BaseRequest
from AI.schemas.orchestrator import AgentOutcome, OrchestratorRequest, OrchestratorResponse
from AI.schemas.specialists import (
    CareerRequest, KnowledgeRequest, ResearchRequest, TeamMatchingRequest,
)


class AgentName(str, Enum):
    PROFILE = "ProfileSkillAgent"
    TASK = "TaskAgent"
    CAREER = "CareerAgent"
    RESEARCH = "ResearchAgent"
    TEAM = "TeamMatchingAgent"
    KNOWLEDGE = "KnowledgeAgent"


class RoutingPlan(BaseModel):
    """Constrained, structured output from the orchestrator's routing LLM call."""
    model_config = ConfigDict(extra="forbid")
    agents: list[AgentName] = Field(default_factory=list, max_length=6)
    profile_text: str | None = Field(default=None, max_length=4000)
    career_goal: str | None = Field(default=None, max_length=160)
    research_interest: str | None = Field(default=None, max_length=200)
    team_project_context: str | None = Field(default=None, max_length=2000)
    required_skills: list[str] = Field(default_factory=list, max_length=20)
    task_action: str = Field(default="generate", pattern="^(generate|evaluate)$")
    task_skill_gaps: list[str] = Field(default_factory=list, max_length=20)
    task_learning_goals: list[str] = Field(default_factory=list, max_length=20)
    task_difficulty: str = Field(default="beginner", pattern="^(beginner|intermediate|advanced)$")
    task_count: int = Field(default=3, ge=1, le=10)
    task_duration_weeks: int | None = Field(default=None, ge=1, le=52)
    task_format: str = Field(default="mixed", pattern="^(coding|reading|project|quiz|mixed)$")
    task_id: str | None = Field(default=None, max_length=100)
    submission_content: str | None = Field(default=None, max_length=20000)
    task_description: str | None = Field(default=None, max_length=4000)
    acceptance_criteria: list[str] = Field(default_factory=list, max_length=20)
    submission_type: str = Field(default="text", pattern="^(code|text|link|file)$")
    time_spent_hours: float | None = Field(default=None, ge=0, le=10000)
    knowledge_question: str | None = Field(default=None, max_length=2000)


class SummaryDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")
    response: str = Field(min_length=1, max_length=8000)


class Orchestrator(BaseAgent):
    """Plans a single or multi-agent workflow and returns a typed combined response.

    Inject a request-scoped platform executor for the four platform-backed specialists.
    A complete agent mapping may be supplied instead for application wiring or tests.
    """

    agent_name = "Orchestrator"
    agent_description = "Routes user requests to T2S specialist agents and combines their results."
    system_prompt = (
        "You are the T2S multi-agent orchestrator. Route only to the six available specialists. "
        "Use multiple agents when a query has distinct needs. Do not answer the user directly. "
        "Return only JSON matching the provided routing schema. For unrelated or unsupported queries, "
        "return an empty agents list. Extract only information present in the request and context."
    )
    AGENT_NAMES = tuple(item.value for item in AgentName)

    def __init__(
        self,
        platform_tools=None,
        agents: Mapping[str, Any] | None = None,
        llm_provider=None,
        provider_name: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            llm_provider=llm_provider,
            provider_name=provider_name,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )
        supplied = dict(agents or {})
        unknown = set(supplied) - set(self.AGENT_NAMES)
        if unknown:
            raise ValueError(f"Unknown specialist agent(s): {', '.join(sorted(unknown))}")
        missing = set(self.AGENT_NAMES) - set(supplied)
        if missing and platform_tools is None and missing.intersection({
            "CareerAgent", "ResearchAgent", "TeamMatchingAgent", "KnowledgeAgent"
        }):
            raise TypeError("platform_tools is required to construct platform-backed specialist agents.")
        defaults = {
            "ProfileSkillAgent": lambda: ProfileSkillAgent(llm_provider=self.llm),
            "TaskAgent": lambda: TaskAgent(llm_provider=self.llm),
            "CareerAgent": lambda: CareerAgent(platform_tools, llm_provider=self.llm),
            "ResearchAgent": lambda: ResearchAgent(platform_tools, llm_provider=self.llm),
            "TeamMatchingAgent": lambda: TeamMatchingAgent(platform_tools, llm_provider=self.llm),
            "KnowledgeAgent": lambda: KnowledgeAgent(platform_tools, llm_provider=self.llm),
        }
        self.agents = {name: supplied.get(name) or defaults[name]() for name in self.AGENT_NAMES}

    def run(self, request: OrchestratorRequest) -> OrchestratorResponse:
        return self._process(request)

    def _process(self, request: BaseRequest) -> OrchestratorResponse:
        if not isinstance(request, OrchestratorRequest):
            raise AgentError("Orchestrator requires an OrchestratorRequest.", agent_name=self.agent_name)
        request_id = str(uuid.uuid4())
        context = "\n".join(
            f"{turn.role}: {turn.content[-1500:]}" for turn in request.conversation[-8:]
        )
        if request.context:
            supplied_context = json.dumps(request.context, ensure_ascii=False, default=str)
            supplied_context = supplied_context[-4000:]
            context = f"{context}\nApplication context: {supplied_context}" if context else supplied_context
        context = context[-12000:]
        routing_prompt = json.dumps({
            "query": request.query,
            "conversation_context": context,
            "available_agents": [
                {"name": name, "description": agent.agent_description}
                for name, agent in self.agents.items()
            ],
            "routing_schema": RoutingPlan.model_json_schema(),
            "instructions": (
                "Select every specialist needed, at most once. Extract parameters only when stated or clearly implied. "
                "TaskAgent supports generate or evaluate here; do not route progress requests. "
                "Return an empty agents list for unrelated queries."
            ),
        }, ensure_ascii=False)
        try:
            plan = self._structured_invoke(routing_prompt, RoutingPlan)
        except Exception:
            return OrchestratorResponse(
                success=False,
                response="I couldn't determine which T2S service can handle that request. Please rephrase it.",
                request_id=request_id,
            )
        names = list(dict.fromkeys(item.value for item in plan.agents))
        if not names:
            return OrchestratorResponse(
                success=False,
                response="I couldn't match that request to an available T2S specialist. Try asking about profiles and skills, learning tasks, careers, research, team matching, or platform knowledge.",
                request_id=request_id,
            )

        outcomes: list[AgentOutcome] = []
        for name in names:
            try:
                result = self._dispatch(name, request, plan, context)
                outcomes.append(AgentOutcome(agent=name, success=True, result=self._json_value(result)))
            except Exception as exc:
                outcomes.append(AgentOutcome(
                    agent=name,
                    success=False,
                    error=f"{name} could not complete this part of the request ({type(exc).__name__}).",
                ))

        successful = [item for item in outcomes if item.success]
        summary = self._aggregate(request.query, successful, outcomes)
        return OrchestratorResponse(
            success=bool(successful),
            response=summary,
            routed_agents=names,
            outcomes=outcomes,
            request_id=request_id,
        )

    def _structured_invoke(self, prompt: str, model: type[BaseModel]):
        raw = self.invoke(user_input=prompt)
        text = raw.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[-1]
            if text.endswith("```"):
                text = text[:-3]
        try:
            return model.model_validate_json(text.strip())
        except (PydanticValidationError, ValueError) as exc:
            raise AgentError(
                "The orchestrator model returned invalid structured output.",
                agent_name=self.agent_name,
            ) from exc

    def _dispatch(self, name: str, request: OrchestratorRequest, plan: RoutingPlan, context: str):
        contextual_query = f"Conversation context:\n{context}\n\nCurrent request:\n{request.query}" if context else request.query
        if name == "ProfileSkillAgent":
            profile = (
                f"Supplied profile details:\n{plan.profile_text}\n\n{contextual_query}"
                if plan.profile_text else contextual_query
            )
            result = self.agents[name].analyze_profile_structured(profile)
            return result
        if name == "TaskAgent":
            agent = self.agents[name]
            if plan.task_action == "evaluate":
                if not plan.task_id or not plan.submission_content:
                    raise ValueError("Evaluation requires a task ID and submission content.")
                return agent.evaluate_submission(
                    task_id=plan.task_id,
                    submission_content=plan.submission_content,
                    task_description=plan.task_description or contextual_query,
                    acceptance_criteria=plan.acceptance_criteria,
                    submission_type=plan.submission_type,
                    time_spent_hours=plan.time_spent_hours,
                )
            return agent.generate_tasks(
                skill_gaps=plan.task_skill_gaps,
                learning_goals=plan.task_learning_goals or [request.query],
                student_profile=contextual_query,
                difficulty=plan.task_difficulty,
                task_count=plan.task_count,
                duration_weeks=plan.task_duration_weeks,
                preferred_format=plan.task_format,
            )
        if name == "CareerAgent":
            return self.agents[name].recommend(CareerRequest(
                career_goal=plan.career_goal or request.query[:160],
                context={"conversation": context, "query": request.query},
            ))
        if name == "ResearchAgent":
            return self.agents[name].prepare(ResearchRequest(
                area_of_interest=plan.research_interest or request.query[:200],
                context={"conversation": context, "query": request.query},
            ))
        if name == "TeamMatchingAgent":
            project_context = plan.team_project_context or contextual_query
            project_context = project_context[:2000]
            return self.agents[name].match(TeamMatchingRequest(
                project_context=project_context,
                required_skills=plan.required_skills,
                context={"conversation": context, "query": request.query},
            ))
        if name == "KnowledgeAgent":
            question = plan.knowledge_question or contextual_query
            return self.agents[name].answer(KnowledgeRequest(
                question=question[:2000],
                context={"conversation": context, "query": request.query},
            ))
        raise ValueError("Unknown agent route.")

    def _aggregate(self, query: str, successful: list[AgentOutcome], all_outcomes: list[AgentOutcome]) -> str:
        if not successful:
            failures = "; ".join(item.error or f"{item.agent} failed" for item in all_outcomes)
            return f"I couldn't complete the request. {failures}"
        prompt = json.dumps({
            "user_query": query,
            "agent_results": [
                {"agent": item.agent, "result": item.result} for item in successful
            ],
            "failed_agents": [item.agent for item in all_outcomes if not item.success],
            "response_schema": SummaryDraft.model_json_schema(),
            "instructions": "Summarize the supplied results clearly. Do not add facts or recommendations absent from them. Mention partial failures when relevant. Return JSON only.",
        }, ensure_ascii=False)
        try:
            return self._structured_invoke(prompt, SummaryDraft).response
        except Exception:
            sections = [f"{item.agent}: {json.dumps(item.result, ensure_ascii=False)}" for item in successful]
            failed = [item.agent for item in all_outcomes if not item.success]
            if failed:
                sections.append("Could not complete: " + ", ".join(failed) + ".")
            return "\n\n".join(sections)

    @staticmethod
    def _json_value(value: Any) -> Any:
        if isinstance(value, BaseModel):
            return value.model_dump(mode="json")
        if hasattr(value, "model_dump"):
            return value.model_dump(mode="json")
        if isinstance(value, (str, int, float, bool, list, dict)) or value is None:
            return value
        return str(value)
