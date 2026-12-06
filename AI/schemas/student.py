"""Schemas for the student study assistant."""
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from AI.schemas.base import BaseRequest


class StudentRequest(BaseRequest):
    query: str = Field(min_length=1, max_length=4000)
    operation: Literal[
        "tutor", "resources", "assignments", "schedule", "roadmap",
        "progress", "next_step", "reminder",
    ] = "tutor"
    conversation: list[dict[str, str]] = Field(default_factory=list, max_length=20)


class StudentAnswerDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answer: str = Field(min_length=1, max_length=6000)
    follow_up: str | None = Field(default=None, max_length=500)


class StudentAnswer(BaseModel):
    answer: str
    evidence: dict[str, Any] = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list)
    reminder_created: bool = False
