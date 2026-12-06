"""Request and response contracts for the AI multi-agent orchestrator."""
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from AI.schemas.base import BaseRequest


class ConversationTurn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class OrchestratorRequest(BaseRequest):
    query: str = Field(min_length=1, max_length=4000)
    conversation: list[ConversationTurn] = Field(default_factory=list, max_length=20)


class AgentOutcome(BaseModel):
    model_config = ConfigDict(extra="forbid")
    agent: str
    success: bool
    result: Any = None
    error: str | None = None


class OrchestratorResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    success: bool
    response: str
    routed_agents: list[str] = Field(default_factory=list)
    outcomes: list[AgentOutcome] = Field(default_factory=list)
    request_id: str
    retry_after_seconds: float | None = None
