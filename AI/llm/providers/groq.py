"""Groq LLM provider with bounded, retry-after-aware 429 handling."""
from __future__ import annotations

import asyncio
import logging
import math
import random
import re
import threading
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Optional

from langchain_core.messages import BaseMessage
from langchain_core.outputs import ChatGeneration, LLMResult
from langchain_groq import ChatGroq

from AI.exceptions import LLMProviderError
from AI.llm.providers.base import BaseLLMProvider


RATE_LIMIT_MESSAGE = "The AI service is temporarily rate-limited. Please try again shortly."
logger = logging.getLogger(__name__)


class GroqProvider(BaseLLMProvider):
    """Groq provider; SDK retries are disabled so 429 handling is bounded here."""

    BASE_RETRY_DELAY_SECONDS = 0.5
    MAX_RETRY_DELAY_SECONDS = 8.0
    MAX_PROVIDER_RETRY_AFTER_SECONDS = 60.0
    MAX_TOTAL_RETRY_WAIT_SECONDS = 45.0
    MAX_CONCURRENT_REQUESTS = 2

    def __init__(
        self,
        api_key: str,
        model: str = "openai/gpt-oss-20b",
        temperature: float = 0.3,
        max_tokens: Optional[int] = None,
        timeout: int = 60,
        max_retries: int = 3,
    ):
        if not api_key or not api_key.strip():
            raise LLMProviderError(
                "Groq API key is required",
                provider="GroqProvider",
                details={"model": model},
            )
        super().__init__(model, temperature, max_tokens, timeout, max_retries)
        self.api_key = api_key.strip()
        self._request_semaphore = threading.BoundedSemaphore(self.MAX_CONCURRENT_REQUESTS)

    def _create_client(self) -> ChatGroq:
        """Create ChatGroq with its internal retry loop disabled."""
        return ChatGroq(
            model=self.model,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            timeout=self.timeout,
            max_retries=0,
            groq_api_key=self.api_key,
        )

    def _retry_delay(self, retry_index: int, retry_after: float | None) -> float:
        ceiling = min(
            self.MAX_RETRY_DELAY_SECONDS,
            self.BASE_RETRY_DELAY_SECONDS * (2 ** retry_index),
        )
        jitter = random.uniform(0.0, min(self.BASE_RETRY_DELAY_SECONDS, self.MAX_RETRY_DELAY_SECONDS - ceiling))
        if retry_after is not None:
            return retry_after + random.uniform(0.0, self.BASE_RETRY_DELAY_SECONDS)
        return ceiling + jitter

    @staticmethod
    def _status_code(exc: Exception) -> int | None:
        status = getattr(exc, "status_code", None)
        response = getattr(exc, "response", None)
        if status is None and response is not None:
            status = getattr(response, "status_code", None)
        try:
            return int(status) if status is not None else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _headers(exc: Exception) -> Any:
        response = getattr(exc, "response", None)
        return getattr(response, "headers", None) or getattr(exc, "headers", None) or {}

    @staticmethod
    def _parse_retry_after(value: Any) -> float | None:
        if value is None:
            return None
        try:
            seconds = float(value)
        except (TypeError, ValueError):
            text = str(value).strip()
            if re.fullmatch(r"(?:(?:\d+(?:\.\d+)?)(?:ms|s|m|h))+", text, re.IGNORECASE):
                seconds = 0.0
                for amount, unit in re.findall(r"(\d+(?:\.\d+)?)(ms|s|m|h)", text, re.IGNORECASE):
                    multiplier = {"ms": 0.001, "s": 1.0, "m": 60.0, "h": 3600.0}[unit.lower()]
                    seconds += float(amount) * multiplier
            else:
                try:
                    retry_at = parsedate_to_datetime(text)
                    if retry_at.tzinfo is None:
                        retry_at = retry_at.replace(tzinfo=timezone.utc)
                    seconds = (retry_at - datetime.now(timezone.utc)).total_seconds()
                except (TypeError, ValueError, OverflowError):
                    return None
        return seconds if seconds >= 0 else None

    @classmethod
    def _retry_after_seconds(cls, exc: Exception) -> float | None:
        direct = getattr(exc, "retry_after", None)
        candidates = [direct]
        headers = cls._headers(exc)
        if hasattr(headers, "items"):
            lowered = {str(key).lower(): value for key, value in headers.items()}
            candidates.extend((
                lowered.get("retry-after"),
                lowered.get("x-ratelimit-reset-requests"),
                lowered.get("x-ratelimit-reset-tokens"),
            ))
        parsed = [seconds for value in candidates if (seconds := cls._parse_retry_after(value)) is not None]
        return max(parsed) if parsed else None

    @classmethod
    def _rate_limit_metadata(cls, exc: Exception, retry_after: float | None) -> dict[str, Any]:
        headers = cls._headers(exc)
        lowered = {str(key).lower(): value for key, value in headers.items()} if hasattr(headers, "items") else {}

        def number(name: str) -> float | None:
            try:
                return float(lowered[name])
            except (KeyError, TypeError, ValueError):
                return None

        requests_remaining = number("x-ratelimit-remaining-requests")
        tokens_remaining = number("x-ratelimit-remaining-tokens")
        error_text = str(getattr(exc, "message", "") or exc).lower()
        if "tokens per minute" in error_text or re.search(r"\btpm\b", error_text):
            limit_type = "tpm"
        elif "requests per minute" in error_text or re.search(r"\brpm\b", error_text):
            limit_type = "rpm"
        elif tokens_remaining is not None and tokens_remaining <= 0:
            limit_type = "tpm"
        elif requests_remaining is not None and requests_remaining <= 0:
            limit_type = "rpm"
        else:
            limit_type = "unknown"
        return {
            "rate_limit_type": limit_type,
            "retry_after_seconds": retry_after,
            "requests_remaining": requests_remaining,
            "tokens_remaining": tokens_remaining,
            "requests_limit": number("x-ratelimit-limit-requests"),
            "tokens_limit": number("x-ratelimit-limit-tokens"),
        }

    def _rate_limited_error(self, retry_after: float | None, details: dict[str, Any] | None = None) -> LLMProviderError:
        message = RATE_LIMIT_MESSAGE
        if retry_after is not None and retry_after > 0:
            message = (
                "The AI service is temporarily rate-limited. "
                f"Please try again in about {math.ceil(retry_after)} seconds."
            )
        return LLMProviderError(
            message,
            provider="GroqProvider",
            details={
                "model": self.model,
                "rate_limited": True,
                **(details or {"retry_after_seconds": retry_after}),
            },
        )

    def _provider_error(self) -> LLMProviderError:
        return LLMProviderError(
            "The Groq AI service could not complete the request. Please try again later.",
            provider="GroqProvider",
            details={"model": self.model, "rate_limited": False},
        )

    def invoke(self, messages: list[BaseMessage]) -> LLMResult:
        """Invoke Groq and retry only 429 responses, preserving LangChain's result type."""
        with self._request_semaphore:
            return self._invoke_with_retries(messages)

    def _invoke_with_retries(self, messages: list[BaseMessage]) -> LLMResult:
        retries = max(0, int(self.max_retries))
        total_wait = 0.0
        for attempt in range(retries + 1):
            try:
                response = self.client.invoke(messages)
                return LLMResult(generations=[[ChatGeneration(message=response)]])
            except Exception as exc:
                if self._status_code(exc) != 429:
                    raise self._provider_error() from None
                retry_after = self._retry_after_seconds(exc)
                details = self._rate_limit_metadata(exc, retry_after)
                logger.warning(
                    "Groq rate limited (type=%s, retry_after_seconds=%s, requests_remaining=%s, "
                    "tokens_remaining=%s, attempt=%s)",
                    details["rate_limit_type"], retry_after, details["requests_remaining"],
                    details["tokens_remaining"], attempt + 1,
                )
                if attempt >= retries or (
                    retry_after is not None
                    and retry_after > self.MAX_PROVIDER_RETRY_AFTER_SECONDS
                ):
                    raise self._rate_limited_error(retry_after, details) from None
                delay = self._retry_delay(attempt, retry_after)
                if total_wait + delay > self.MAX_TOTAL_RETRY_WAIT_SECONDS:
                    raise self._rate_limited_error(retry_after, details) from None
                time.sleep(delay)
                total_wait += delay
        raise self._rate_limited_error(None)

    async def ainvoke(self, messages: list[BaseMessage]) -> LLMResult:
        """Async counterpart to invoke with the same bounded 429 policy."""
        await asyncio.to_thread(self._request_semaphore.acquire)
        try:
            return await self._ainvoke_with_retries(messages)
        finally:
            self._request_semaphore.release()

    async def _ainvoke_with_retries(self, messages: list[BaseMessage]) -> LLMResult:
        retries = max(0, int(self.max_retries))
        total_wait = 0.0
        for attempt in range(retries + 1):
            try:
                response = await self.client.ainvoke(messages)
                return LLMResult(generations=[[ChatGeneration(message=response)]])
            except Exception as exc:
                if self._status_code(exc) != 429:
                    raise self._provider_error() from None
                retry_after = self._retry_after_seconds(exc)
                details = self._rate_limit_metadata(exc, retry_after)
                logger.warning(
                    "Groq rate limited (type=%s, retry_after_seconds=%s, requests_remaining=%s, "
                    "tokens_remaining=%s, attempt=%s)",
                    details["rate_limit_type"], retry_after, details["requests_remaining"],
                    details["tokens_remaining"], attempt + 1,
                )
                if attempt >= retries or (
                    retry_after is not None
                    and retry_after > self.MAX_PROVIDER_RETRY_AFTER_SECONDS
                ):
                    raise self._rate_limited_error(retry_after, details) from None
                delay = self._retry_delay(attempt, retry_after)
                if total_wait + delay > self.MAX_TOTAL_RETRY_WAIT_SECONDS:
                    raise self._rate_limited_error(retry_after, details) from None
                await asyncio.sleep(delay)
                total_wait += delay
        raise self._rate_limited_error(None)
