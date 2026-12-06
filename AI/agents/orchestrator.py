"""Routes requests across the existing T2S specialist agents and aggregates results."""
from __future__ import annotations

import json
import logging
import re
import uuid
from enum import Enum
from typing import Any, Mapping

from pydantic import BaseModel, ConfigDict, Field, ValidationError as PydanticValidationError

from AI.agents.base import BaseAgent
from AI.agents.career_agent import CareerAgent
from AI.agents.knowledge_agent import KnowledgeAgent
from AI.agents.profile_skill_agent import ProfileSkillAgent
from AI.agents.research_agent import ResearchAgent
from AI.agents.student_agent import StudentAgent
from AI.agents.task_agent import TaskAgent
from AI.agents.team_matcing_agent import TeamMatchingAgent
from AI.exceptions import AgentError, LLMProviderError, ToolError
from AI.schemas.base import BaseRequest
from AI.schemas.orchestrator import (
    AgentOutcome, ConversationTurn, OrchestratorRequest, OrchestratorResponse,
)
from AI.schemas.specialists import (
    CareerRequest, KnowledgeRequest, ResearchRequest, TeamMatchingRequest,
)
from AI.schemas.student import StudentRequest

logger = logging.getLogger(__name__)


class AgentName(str, Enum):
    PROFILE = "ProfileSkillAgent"
    TASK = "TaskAgent"
    CAREER = "CareerAgent"
    RESEARCH = "ResearchAgent"
    TEAM = "TeamMatchingAgent"
    KNOWLEDGE = "KnowledgeAgent"
    STUDENT = "StudentAgent"


class RoutingPlan(BaseModel):
    """Constrained, structured output from the orchestrator's routing LLM call."""
    model_config = ConfigDict(extra="forbid")
    agents: list[AgentName] = Field(default_factory=list, max_length=7)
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
    student_operation: str = Field(
        default="tutor",
        pattern="^(tutor|resources|assignments|schedule|roadmap|progress|next_step|reminder)$",
    )


class SummaryDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")
    response: str = Field(min_length=1, max_length=8000)


class Orchestrator(BaseAgent):
    """Plans a single or multi-agent workflow and returns a typed combined response.

    Inject a request-scoped platform executor for the platform-backed specialists.
    A complete agent mapping may be supplied instead for application wiring or tests.
    """

    agent_name = "Orchestrator"
    agent_description = "Routes user requests to T2S specialist agents and combines their results."
    _GENERAL_RESPONSE_PROMPT = (
        "You are a helpful general assistant in the T2S platform. Answer the user's question directly using "
        "reliable general knowledge and the supplied conversation. Do not claim to have queried or seen T2S "
        "database records unless they are explicitly included in the conversation or current request. Never "
        "invent user skills, profile facts, projects, opportunities, assignments, schedules, or citations. "
        "When a question requires private T2S data that is not available, say you cannot verify that data, then "
        "offer general guidance that is still useful."
    )
    system_prompt = (
        "You are the T2S multi-agent orchestrator. Route only to the available specialists. "
        "Use multiple agents when a query has distinct needs. Do not answer the user directly. "
        "Return only JSON matching the provided routing schema. For unrelated or unsupported queries, "
        "return an empty agents list. Extract only information present in the request and context."
    )
    AGENT_NAMES = tuple(item.value for item in AgentName)
    _INTENT_PATTERNS = {
        AgentName.CAREER: re.compile(
            r"\b(career|careers|job|jobs|profession|professional path|career path|career plan|"
            r"career planning|become (?:a|an)|get hired|job interview|resume|target career)\b",
            re.IGNORECASE,
        ),
        AgentName.RESEARCH: re.compile(
            r"\b(research|researcher|research topic|research project|research opportunity|"
            r"research area|academic study)\b", re.IGNORECASE,
        ),
        AgentName.TASK: re.compile(
            r"\b(learning plan|study plan|learn this week|learning goals?|practice exercises?|coding exercises?|"
            r"track my tasks progress|"
            r"progress on my tasks|generate tasks?)\b", re.IGNORECASE,
        ),
        AgentName.PROFILE: re.compile(
            r"\b(profile|show (?:me )?my skills|(?:analy[sz]e|review) my skills|"
            r"skills am i missing|missing skills|skill gaps?|improve my skills)\b",
            re.IGNORECASE,
        ),
        AgentName.TEAM: re.compile(
            r"\b(teammates?|team members?|project team|build a team|find (?:me )?a team|"
            r"complementary skills|team matching)\b", re.IGNORECASE,
        ),
        AgentName.KNOWLEDGE: re.compile(
            r"\b(platform documentation|api documentation|tutorials?|documentation|docs|"
            r"platform resources?|useful guides?|learning materials?)\b", re.IGNORECASE,
        ),
        AgentName.STUDENT: re.compile(
            r"\b(explain|teach me|practice questions?|quiz me|generate (?:practice )?questions?|"
            r"help (?:me )?with|help with my studies|study help|binary search|programming error|debug|"
            r"free (?:dsa|data structures|algorithms?) courses?|courses? for|learning resources?|"
            r"what should i learn|what should i do next|learning roadmap|study roadmap|"
            r"assignments? (?:do i have|this week|upcoming|due)|assignment deadlines?|"
            r"upcoming classes|classes tomorrow|classes next week|class schedule|remind me|set a reminder|create a reminder|"
            r"learning progress|my progress|what to study next)\b", re.IGNORECASE,
        ),
    }
    _RESEARCH_TEAM_PATTERN = re.compile(
        r"\b(?:research(?:\s+(?:team|group|lab)s?)|(?:team|group|lab)s?\s+(?:for|about|doing)\s+research)\b",
        re.IGNORECASE,
    )
    _FOLLOW_UP_PATTERN = re.compile(
        r"\b(that|it|those|them|this|more|continue|go on|what about|how about|"
        r"tell me more|expand on|which skills|what skills should i (?:build|learn))\b",
        re.IGNORECASE,
    )
    _CORRECTION_PATTERN = re.compile(
        r"\b(no,?\s+)?(you(?:'re| are) a?wrong|that(?:'s| is) not what i meant|"
        r"you misunderstood me|i already know|i know .{1,80}|not what i meant)\b",
        re.IGNORECASE,
    )
    _CONTEXTUAL_FOLLOW_UP_PATTERN = re.compile(
        r"\b(what should i do next|what should i learn after this|learn after this|"
        r"explain (?:that|it|this) again|already know|you misunderstood|"
        r"not what i meant|you(?:'re| are) wrong|what should i learn after)\b",
        re.IGNORECASE,
    )
    _STUDENT_OPERATION_PATTERNS = (
        ("resources", re.compile(r"\b(course|courses|learning resource|study material)\b", re.I)),
        ("assignments", re.compile(r"\b(assignment|assignments|task deadline|tasks? due)\b", re.I)),
        ("schedule", re.compile(r"\b(class schedule|upcoming classes|my classes|class tomorrow)\b", re.I)),
        ("reminder", re.compile(r"\b(remind me|reminder)\b", re.I)),
        ("roadmap", re.compile(r"\b(roadmap|learning path)\b", re.I)),
        ("progress", re.compile(r"\b(my progress|learning progress|progress on)\b", re.I)),
        ("next_step", re.compile(r"\b(what should i learn|what should i do next|what to study next)\b", re.I)),
    )
    _GREETING_PATTERN = re.compile(
        r"^(?:hi|hello|hey|good morning|good afternoon|good evening)[!. ,]*$",
        re.IGNORECASE,
    )
    _ACKNOWLEDGEMENT_PATTERN = re.compile(
        r"^(?:thanks|thank you|thx|ok|okay|got it|understood|great|cool|You're welcome)[!. ,]*$",
        re.IGNORECASE,
    )
    _GENERAL_KNOWLEDGE_PATTERN = re.compile(
        r"\b(what is|who is|where is|when is|how does|how to|define|definition of|"
        r"meaning of|capital of|tell me about|explain the concept|fun fact|joke|"
        r"recipe|weather|news|invented by|discovered by|population of|"
        r"\d+\s*[\+\-\*/%]\s*\d+|convert|translate|who won|who wrote)\b",
        re.IGNORECASE,
    )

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
            "ProfileSkillAgent": lambda: ProfileSkillAgent(
                platform_tools=platform_tools, llm_provider=self.llm
            ),
            "TaskAgent": lambda: TaskAgent(
                platform_tools=platform_tools, llm_provider=self.llm
            ),
            "CareerAgent": lambda: CareerAgent(platform_tools, llm_provider=self.llm),
            "ResearchAgent": lambda: ResearchAgent(platform_tools, llm_provider=self.llm),
            "TeamMatchingAgent": lambda: TeamMatchingAgent(platform_tools, llm_provider=self.llm),
            "KnowledgeAgent": lambda: KnowledgeAgent(platform_tools, llm_provider=self.llm),
            "StudentAgent": lambda: StudentAgent(platform_tools, llm_provider=self.llm) if platform_tools is not None else None,
        }
        self.agents = {}
        for name in self.AGENT_NAMES:
            agent = supplied.get(name) or defaults[name]()
            if agent is not None:
                self.agents[name] = agent

    def run(self, request: OrchestratorRequest) -> OrchestratorResponse:
        return self._process(request)

    def _process(self, request: BaseRequest) -> OrchestratorResponse:
        if not isinstance(request, OrchestratorRequest):
            raise AgentError("Orchestrator requires an OrchestratorRequest.", agent_name=self.agent_name)
        request_id = str(uuid.uuid4())
        conversational_reply = self._small_talk_reply(request.query)
        if conversational_reply is not None:
            return OrchestratorResponse(
                success=True, response=conversational_reply, request_id=request_id,
            )
        if (
            self._CORRECTION_PATTERN.search(request.query)
            or self._CONTEXTUAL_FOLLOW_UP_PATTERN.search(request.query)
        ) and not self._prior_user_intents(request.conversation) and not any(
            pattern.search(request.query) for pattern in self._INTENT_PATTERNS.values()
        ):
            return OrchestratorResponse(
                success=True,
                response="Sorry I missed the mark. What part should I correct, or what did you mean?",
                request_id=request_id,
            )
        context = "\n".join(
            f"{turn.role}: {turn.content[-1500:]}" for turn in request.conversation[-8:]
        )
        if request.context:
            supplied_context = json.dumps(request.context, ensure_ascii=False, default=str)
            supplied_context = supplied_context[-4000:]
            context = f"{context}\nApplication context: {supplied_context}" if context else supplied_context
        context = context[-12000:]
        inferred = self._infer_intents(request.query, request.conversation)
        routing_prompt = json.dumps({
            "query": request.query,
            "conversation_context": context,
            "available_agents": [
                {"name": name, "description": agent.agent_description}
                for name, agent in self.agents.items()
            ],
            "routing_schema": RoutingPlan.model_json_schema(),
            "instructions": (
                "Classify the user's intent from the current request and conversation, even when phrased as a "
                "question, request, or follow-up. Route career planning, career paths, job preparation, and "
                "skills for a target career to CareerAgent. Route research topics, projects, and opportunities "
                "to ResearchAgent. Route learning plans, study goals, practice exercises, and learning progress "
                "to TaskAgent. Route profile reviews and general skill-gap questions to ProfileSkillAgent. "
                "Route teammate discovery and complementary project skills to TeamMatchingAgent. Route tutorials, "
                "documentation, and platform learning materials to KnowledgeAgent. Route academic tutoring, "
                "verified course/resource discovery, the user's own assignments/progress, class schedule questions, "
                "personalized study roadmaps/next steps, and reminder requests to StudentAgent. StudentAgent can "
                "report unavailable schedules/reminders and must never claim success without tool evidence. "
                "Choose student_operation from tutor, resources, assignments, schedule, roadmap, progress, "
                "next_step, reminder. For example, 'Explain binary search' and 'Find free DSA courses' use "
                "StudentAgent. For example, 'Help me plan my career' "
                "and 'How can I become a Data Scientist?' use CareerAgent; 'Find research opportunities' uses "
                "ResearchAgent; 'Create a weekly learning plan' uses TaskAgent; 'Analyze my skills' uses "
                "ProfileSkillAgent; 'Help me find teammates' uses TeamMatchingAgent; and 'Find learning resources' "
                "uses KnowledgeAgent. These examples illustrate capabilities and are not an exhaustive phrase list. "
                "Use multiple specialists for distinct intents. TaskAgent supports generate or evaluate here; "
                "do not route progress requests to TaskAgent unless they concern learning/task progress. Extract "
                "parameters only when stated or clearly implied. Return an empty agents list only for unrelated "
                "or unsupported requests."
            ),
        }, ensure_ascii=False)
        fast_route = len(inferred) == 1 and not re.search(r"\b(and|also|plus)\b", request.query, re.I)
        if not inferred:
            plan = RoutingPlan()
        elif fast_route:
            plan = RoutingPlan(agents=inferred)
        else:
            try:
                plan = self._structured_invoke(routing_prompt, RoutingPlan)
            except LLMProviderError as exc:
                if exc.details.get("rate_limited"):
                    return OrchestratorResponse(
                        success=False,
                        response=exc.message,
                        request_id=request_id,
                        retry_after_seconds=exc.details.get("retry_after_seconds"),
                    )
                plan = RoutingPlan(agents=inferred)
            except Exception:
                plan = RoutingPlan(agents=inferred)
        names = list(dict.fromkeys(item.value for item in plan.agents))
        contextual = (
            self._FOLLOW_UP_PATTERN.search(request.query)
            or self._CORRECTION_PATTERN.search(request.query)
            or self._CONTEXTUAL_FOLLOW_UP_PATTERN.search(request.query)
        )
        inherited = self._prior_user_intents(request.conversation) if contextual else []
        if inherited:
            # History is authoritative for referential messages even if the routing
            # model mistakes a correction or a career follow-up for a new intent.
            names = list(dict.fromkeys(item.value for item in inherited))
        elif not names:
            inferred = self._infer_intents(request.query, request.conversation)
            names = list(dict.fromkeys(item.value for item in inferred))
        if self._RESEARCH_TEAM_PATTERN.search(request.query):
            names = [AgentName.TEAM.value]
        if not names:
            try:
                reply = self._direct_general_response(request)
                if reply and reply.strip():
                    return OrchestratorResponse(
                        success=True,
                        response=reply.strip(),
                        request_id=request_id,
                    )
            except LLMProviderError as exc:
                if exc.details.get("rate_limited"):
                    return OrchestratorResponse(
                        success=False,
                        response=exc.message,
                        request_id=request_id,
                        retry_after_seconds=exc.details.get("retry_after_seconds"),
                    )
            except Exception:
                logger.exception("Direct LLM fallback failed (request_id=%s)", request_id)
            return OrchestratorResponse(
                success=False,
                response="I couldn't complete that response just now. Please try again.",
                request_id=request_id,
            )

        if "StudentAgent" in names:
            inferred_operation = self._infer_student_operation(request.query)
            if inferred_operation is not None:
                plan.student_operation = inferred_operation

        outcomes: list[AgentOutcome] = []
        platform_data_unavailable = False
        for name in names:
            try:
                result = self._dispatch(name, request, plan, context)
                outcomes.append(AgentOutcome(agent=name, success=True, result=self._json_value(result)))
            except Exception as exc:
                is_rate_limited = isinstance(exc, LLMProviderError) and exc.details.get("rate_limited")
                platform_data_unavailable = platform_data_unavailable or self._caused_by_tool_error(exc)
                outcomes.append(AgentOutcome(
                    agent=name,
                    success=False,
                    error=f"{name} could not complete this part of the request.",
                ))
                if is_rate_limited:
                    completed = any(item.success for item in outcomes)
                    return OrchestratorResponse(
                        success=completed,
                        response=(
                            "I completed part of your request, but " + exc.message
                            + " The remaining response is unavailable for now."
                            if completed
                            else exc.message
                        ),
                        routed_agents=names,
                        outcomes=outcomes,
                        request_id=request_id,
                        retry_after_seconds=exc.details.get("retry_after_seconds"),
                    )

        successful = [item for item in outcomes if item.success]
        if not successful and platform_data_unavailable:
            try:
                reply = self._direct_general_response(request, platform_data_unavailable=True)
                if reply and reply.strip():
                    return OrchestratorResponse(
                        success=True,
                        response=reply.strip(),
                        routed_agents=names,
                        outcomes=outcomes,
                        request_id=request_id,
                    )
            except LLMProviderError as exc:
                if exc.details.get("rate_limited"):
                    return OrchestratorResponse(
                        success=False,
                        response=exc.message,
                        routed_agents=names,
                        outcomes=outcomes,
                        request_id=request_id,
                        retry_after_seconds=exc.details.get("retry_after_seconds"),
                    )
            except Exception:
                logger.exception("General fallback after platform data failure failed (request_id=%s)", request_id)
        if self._RESEARCH_TEAM_PATTERN.search(request.query) and successful:
            result = successful[0].result
            teams = result.get("research_teams", []) if isinstance(result, dict) else []
            if teams:
                details = []
                for team in teams:
                    if not isinstance(team, dict):
                        continue
                    projects = team.get("research_project_titles", [])
                    details.append(
                        f"- {team.get('name', 'Listed research team')} "
                        f"({team.get('active_member_count', 0)} active members)"
                        + (f"; projects: {', '.join(projects)}" if projects else "")
                    )
                summary = (
                    "Active public research teams returned by the platform database:\n"
                    + "\n".join(details)
                    if details
                    else "No matching active public research teams are currently listed in the platform database."
                )
            else:
                summary = "No matching active public research teams are currently listed in the platform database."
        else:
            summary, retry_after = self._aggregate(request.query, successful, outcomes)
        if self._RESEARCH_TEAM_PATTERN.search(request.query) and successful:
            retry_after = None
        return OrchestratorResponse(
            success=bool(successful),
            response=summary,
            routed_agents=names,
            outcomes=outcomes,
            request_id=request_id,
            retry_after_seconds=retry_after,
        )

    @classmethod
    def _small_talk_reply(cls, query: str) -> str | None:
        text = query.strip()
        if cls._GREETING_PATTERN.fullmatch(text):
            return "Hi! What would you like help with today?"
        if cls._ACKNOWLEDGEMENT_PATTERN.fullmatch(text):
            return "You're welcome. Let me know if you'd like to continue."
        return None

    @classmethod
    def _is_general_knowledge_query(cls, query: str) -> bool:
        """Return True when the query is a general-knowledge question with no
        specialist-platform intent, so it should be answered directly by Groq
        instead of being routed to a platform-backed specialist agent."""
        return bool(cls._GENERAL_KNOWLEDGE_PATTERN.search(query))

    @classmethod
    def _prior_user_intents(cls, conversation: list[ConversationTurn]) -> list[AgentName]:
        """Find the nearest prior user request with a recognizable specialist intent."""
        for turn in reversed(conversation):
            if turn.role != "user":
                continue
            if cls._RESEARCH_TEAM_PATTERN.search(turn.content):
                return [AgentName.TEAM]
            prior_agents = [
                agent for agent, pattern in cls._INTENT_PATTERNS.items()
                if pattern.search(turn.content)
            ]
            if prior_agents:
                return prior_agents
        return []

    @classmethod
    def _infer_intents(
        cls, query: str, conversation: list[ConversationTurn]
    ) -> list[AgentName]:
        """Recover supported intents and contextual follow-ups if routing output is unusable."""
        # Resolve referential corrections and follow-ups against history before treating
        # words like "learn" or "skills" as a fresh specialist request.
        contextual = (
            cls._FOLLOW_UP_PATTERN.search(query)
            or cls._CORRECTION_PATTERN.search(query)
            or cls._CONTEXTUAL_FOLLOW_UP_PATTERN.search(query)
        )
        if contextual:
            inherited = cls._prior_user_intents(conversation)
            if inherited:
                return inherited
        if cls._RESEARCH_TEAM_PATTERN.search(query):
            return [AgentName.TEAM]
        return [
            agent for agent, pattern in cls._INTENT_PATTERNS.items()
            if pattern.search(query)
        ]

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

    def _direct_general_response(
        self, request: OrchestratorRequest, *, platform_data_unavailable: bool = False
    ) -> str:
        history = [
            HumanMessage(content=turn.content)
            if turn.role == "user"
            else AIMessage(content=turn.content)
            for turn in request.conversation[-8:]
        ]
        prompt = request.query
        if request.context:
            prompt = json.dumps({
                "question": request.query,
                "available_application_context": request.context,
            }, ensure_ascii=False, default=str)
        system_prompt = self._GENERAL_RESPONSE_PROMPT
        if platform_data_unavailable:
            system_prompt += (
                " A relevant platform data lookup was unavailable for this request. Do not imply it succeeded; "
                "separate any general guidance from verifiable platform data."
            )
        return self.invoke(user_input=prompt, system_prompt=system_prompt, history=history)

    @staticmethod
    def _caused_by_tool_error(exc: Exception) -> bool:
        current: BaseException | None = exc
        visited: set[int] = set()
        while current is not None and id(current) not in visited:
            if isinstance(current, ToolError):
                return True
            visited.add(id(current))
            current = current.__cause__ or current.__context__
        return False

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
                research_team_search=bool(self._RESEARCH_TEAM_PATTERN.search(request.query)),
                context={"conversation": context, "query": request.query},
            ))
        if name == "KnowledgeAgent":
            question = plan.knowledge_question or contextual_query
            return self.agents[name].answer(KnowledgeRequest(
                question=question[:2000],
                context={"conversation": context, "query": request.query},
            ))
        if name == "StudentAgent":
            return self.agents[name].assist(StudentRequest(
                query=request.query,
                operation=plan.student_operation,
                conversation=[turn.model_dump() for turn in request.conversation[-12:]],
                context={"conversation": context},
            ))
        raise ValueError("Unknown agent route.")

    @classmethod
    def _infer_student_operation(cls, query: str) -> str | None:
        for operation, pattern in cls._STUDENT_OPERATION_PATTERNS:
            if pattern.search(query):
                return operation
        return None

    def _aggregate(
        self, query: str, successful: list[AgentOutcome], all_outcomes: list[AgentOutcome]
    ) -> tuple[str, float | None]:
        if not successful:
            return "I couldn't complete the request. Please try again.", None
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
            return self._structured_invoke(prompt, SummaryDraft).response, None
        except LLMProviderError as exc:
            if exc.details.get("rate_limited"):
                return (
                    "I gathered the specialist results, but the AI service was rate-limited while preparing "
                    "the final response. " + exc.message,
                    exc.details.get("retry_after_seconds"),
                )
        except Exception:
            pass
        sections = [f"{item.agent}: {json.dumps(item.result, ensure_ascii=False)}" for item in successful]
        failed = [item.agent for item in all_outcomes if not item.success]
        if failed:
            sections.append("Could not complete: " + ", ".join(failed) + ".")
        return "\n\n".join(sections), None

    @staticmethod
    def _json_value(value: Any) -> Any:
        if isinstance(value, BaseModel):
            return value.model_dump(mode="json")
        if hasattr(value, "model_dump"):
            return value.model_dump(mode="json")
        if isinstance(value, (str, int, float, bool, list, dict)) or value is None:
            return value
        return str(value)
