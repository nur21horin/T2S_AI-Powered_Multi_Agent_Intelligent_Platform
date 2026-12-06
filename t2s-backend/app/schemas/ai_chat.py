"""API contracts for authenticated AI chat requests."""
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ChatMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class AIChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=1, max_length=4000)
    conversation_context: list[ChatMessage] = Field(default_factory=list, max_length=20)
    conversation_id: UUID | None = None

    @field_validator("message")
    @classmethod
    def message_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Message must contain non-whitespace characters.")
        return value.strip()


class AIAgentResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    agent: str
    success: bool
    result: Any = None
    error: str | None = None


class AIChatResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    success: bool
    answer: str
    selected_agents: list[str] = Field(default_factory=list)
    agent_results: list[AIAgentResult] = Field(default_factory=list)
    request_id: str
    conversation_id: UUID | None = None
    retry_after_seconds: float | None = None


class AIConversationHistory(BaseModel):
    conversation_id: UUID
    messages: list[ChatMessage] = Field(default_factory=list)
