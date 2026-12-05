"""Shared BaseAgent adapter for authorized platform tools and validated JSON output."""
import json
from typing import Any, Protocol, TypeVar

from pydantic import BaseModel, ValidationError as PydanticValidationError

from AI.agents.base import BaseAgent
from AI.exceptions import AgentError, ToolError, ValidationError


class PlatformToolCaller(Protocol):
    """The agent receives a callable tool surface, never a database session."""

    def execute(self, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]: ...


class PlatformToolEnvelope(BaseModel):
    success: bool
    data: Any = None
    error: dict[str, Any] | None = None
    explanation: str | None = None


ResponseModel = TypeVar("ResponseModel", bound=BaseModel)


class PlatformAgent(BaseAgent):
    """Base class for specialists that use the authorized platform tool executor."""

    def __init__(
        self,
        platform_tools: PlatformToolCaller | None = None,
        llm_provider=None,
        provider_name: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> None:
        if platform_tools is not None and not callable(getattr(platform_tools, "execute", None)):
            raise TypeError("An authorized platform tool executor is required.")
        self._platform_tools = platform_tools
        super().__init__(
            llm_provider=llm_provider,
            provider_name=provider_name,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )

    def _call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> tuple[Any, str | None]:
        if self._platform_tools is None:
            raise ToolError("No authenticated platform tool executor is configured.", tool_name=name)
        try:
            envelope = PlatformToolEnvelope.model_validate(
                self._platform_tools.execute(name, arguments or {})
            )
        except PydanticValidationError as exc:
            raise ToolError(
                "Platform tool returned an invalid response.", tool_name=name
            ) from exc
        except Exception as exc:
            raise ToolError("Platform tool call failed.", tool_name=name) from exc
        if not envelope.success:
            error = envelope.error or {}
            safe_message = error.get("message")
            raise ToolError(
                safe_message if isinstance(safe_message, str) else "Platform tool call failed.",
                tool_name=name,
                details={"code": error.get("code", "tool_error")},
            )
        return envelope.data, envelope.explanation

    def _invoke_structured(
        self,
        prompt: str,
        response_model: type[ResponseModel],
        system_prompt: str,
    ) -> ResponseModel:
        raw = self.invoke(user_input=prompt, system_prompt=system_prompt)
        text = raw.strip()
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        try:
            payload = json.loads(text.strip())
            return response_model.model_validate(payload)
        except (json.JSONDecodeError, PydanticValidationError, TypeError, ValueError) as exc:
            raise ValidationError(
                "The agent response did not match its structured output schema.",
                field="llm_response",
            ) from exc

    @staticmethod
    def _records(data: Any, *, tool_name: str) -> list[dict[str, Any]]:
        if not isinstance(data, list) or any(not isinstance(row, dict) for row in data):
            raise AgentError(
                "Platform tool returned an invalid record list.",
                agent_name="PlatformAgent",
                details={"tool": tool_name},
            )
        return data
