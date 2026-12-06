"""Bounded retry tests for the Groq LLM adapter."""
from types import SimpleNamespace

import asyncio
from concurrent.futures import ThreadPoolExecutor
import threading
import time

import pytest
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.outputs import LLMResult

from AI.exceptions import LLMProviderError
from AI.llm.providers import groq
from AI.llm.providers.groq import GroqProvider


class FakeHTTPError(Exception):
    def __init__(self, status_code=429, headers=None, detail="private SDK detail"):
        super().__init__(detail)
        self.status_code = status_code
        self.response = SimpleNamespace(status_code=status_code, headers=headers or {})


class FakeClient:
    def __init__(self, results):
        self.results = list(results)
        self.calls = 0

    def invoke(self, messages):
        self.calls += 1
        result = self.results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result

    async def ainvoke(self, messages):
        self.calls += 1
        result = self.results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


def _provider(results, *, max_retries=2):
    provider = GroqProvider(api_key="never-display-this-key", max_retries=max_retries)
    provider._client = FakeClient(results)
    return provider


def test_successful_request_preserves_llm_result_interface():
    provider = _provider([AIMessage(content="ready")])

    result = provider.invoke([HumanMessage(content="hello")])

    assert isinstance(result, LLMResult)
    assert result.generations[0][0].message.content == "ready"
    assert provider.client.calls == 1


def test_429_then_success_retries_and_honors_retry_after(monkeypatch):
    delays = []
    monkeypatch.setattr(groq.time, "sleep", delays.append)
    monkeypatch.setattr(groq.random, "uniform", lambda _lower, _upper: 0.0)
    provider = _provider([
        FakeHTTPError(headers={"retry-after": "1.25"}),
        AIMessage(content="recovered"),
    ])

    result = provider.invoke([HumanMessage(content="hello")])

    assert result.generations[0][0].message.content == "recovered"
    assert provider.client.calls == 2
    assert delays == [1.25]


def test_32_second_provider_reset_is_retried_once(monkeypatch):
    delays = []
    monkeypatch.setattr(groq.time, "sleep", delays.append)
    monkeypatch.setattr(groq.random, "uniform", lambda _lower, _upper: 0.0)
    provider = _provider([
        FakeHTTPError(headers={"retry-after": "32"}),
        AIMessage(content="recovered after reset"),
    ])

    result = provider.invoke([HumanMessage(content="career advice")])

    assert result.generations[0][0].message.content == "recovered after reset"
    assert provider.client.calls == 2
    assert delays == [32.0]


def test_exhausted_429_has_bounded_attempts_and_safe_message(monkeypatch):
    delays = []
    monkeypatch.setattr(groq.time, "sleep", delays.append)
    monkeypatch.setattr(groq.random, "uniform", lambda _lower, _upper: 0.0)
    provider = _provider([FakeHTTPError(), FakeHTTPError(), FakeHTTPError()], max_retries=2)

    with pytest.raises(LLMProviderError) as exc_info:
        provider.invoke([HumanMessage(content="hello")])

    assert provider.client.calls == 3
    assert delays == [0.5, 1.0]
    assert exc_info.value.details["rate_limited"] is True
    assert "temporarily rate-limited" in str(exc_info.value)
    assert "private SDK detail" not in str(exc_info.value)
    assert "never-display-this-key" not in str(exc_info.value)


def test_async_429_retry_preserves_result_and_uses_async_sleep(monkeypatch):
    delays = []

    async def record_delay(delay):
        delays.append(delay)

    monkeypatch.setattr(groq.asyncio, "sleep", record_delay)
    monkeypatch.setattr(groq.random, "uniform", lambda _lower, _upper: 0.0)
    provider = _provider([
        FakeHTTPError(headers={"x-ratelimit-reset-requests": "750ms"}),
        AIMessage(content="async recovered"),
    ])

    result = asyncio.run(provider.ainvoke([HumanMessage(content="hello")]))

    assert isinstance(result, LLMResult)
    assert result.generations[0][0].message.content == "async recovered"
    assert provider.client.calls == 2
    assert delays == [0.75]


def test_total_retry_wait_budget_stops_repeated_long_waits(monkeypatch):
    delays = []
    monkeypatch.setattr(groq.time, "sleep", delays.append)
    monkeypatch.setattr(groq.random, "uniform", lambda _lower, _upper: 0.0)
    provider = _provider([
        FakeHTTPError(headers={"retry-after": "30"}),
        FakeHTTPError(headers={"retry-after": "30"}),
        AIMessage(content="must not be reached"),
    ], max_retries=3)

    with pytest.raises(LLMProviderError) as exc_info:
        provider.invoke([HumanMessage(content="hello")])

    assert provider.client.calls == 2
    assert delays == [30.0]
    assert exc_info.value.details["retry_after_seconds"] == 30.0


def test_exponential_backoff_includes_jitter(monkeypatch):
    delays = []
    monkeypatch.setattr(groq.time, "sleep", delays.append)
    monkeypatch.setattr(groq.random, "uniform", lambda _lower, upper: upper)
    provider = _provider([
        FakeHTTPError(), FakeHTTPError(), AIMessage(content="recovered"),
    ], max_retries=2)

    provider.invoke([HumanMessage(content="hello")])

    assert delays == [1.0, 1.5]


def test_long_provider_retry_after_is_reported_without_early_retry(monkeypatch):
    delays = []
    monkeypatch.setattr(groq.time, "sleep", delays.append)
    provider = _provider([FakeHTTPError(headers={"Retry-After": "61"}), AIMessage(content="unused")])

    with pytest.raises(LLMProviderError) as exc_info:
        provider.invoke([HumanMessage(content="hello")])

    assert provider.client.calls == 1
    assert delays == []
    assert exc_info.value.details["retry_after_seconds"] == 61.0


@pytest.mark.parametrize(("headers", "limit_type", "retry_after"), [
    ({
        "x-ratelimit-remaining-requests": "0",
        "x-ratelimit-remaining-tokens": "4000",
        "x-ratelimit-reset-requests": "1m2.5s",
    }, "rpm", 62.5),
    ({
        "x-ratelimit-remaining-requests": "5",
        "x-ratelimit-remaining-tokens": "0",
        "x-ratelimit-reset-tokens": "750ms",
    }, "tpm", 0.75),
])
def test_rate_limit_type_and_provider_reset_headers_are_reported(headers, limit_type, retry_after):
    provider = _provider([FakeHTTPError(headers=headers)], max_retries=0)

    with pytest.raises(LLMProviderError) as exc_info:
        provider.invoke([HumanMessage(content="hello")])

    assert exc_info.value.details["rate_limit_type"] == limit_type
    assert exc_info.value.details["retry_after_seconds"] == retry_after


def test_concurrent_requests_are_capped_by_the_shared_provider():
    class ConcurrentClient:
        def __init__(self):
            self.active = 0
            self.maximum_active = 0
            self.calls = 0
            self.lock = threading.Lock()

        def invoke(self, messages):
            with self.lock:
                self.active += 1
                self.calls += 1
                self.maximum_active = max(self.maximum_active, self.active)
            time.sleep(0.01)
            with self.lock:
                self.active -= 1
            return AIMessage(content="ok")

    provider = GroqProvider(api_key="never-display-this-key")
    provider._client = ConcurrentClient()
    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(
            lambda _index: provider.invoke([HumanMessage(content="hello")]), range(8)
        ))

    assert len(results) == 8
    assert provider.client.calls == 8
    assert provider.client.maximum_active <= provider.MAX_CONCURRENT_REQUESTS


def test_chatgroq_internal_retries_are_disabled(monkeypatch):
    captured = {}

    def fake_chat_groq(**kwargs):
        captured.update(kwargs)
        return object()

    monkeypatch.setattr(groq, "ChatGroq", fake_chat_groq)
    provider = GroqProvider(api_key="test-key", max_retries=5)

    provider._create_client()

    assert captured["max_retries"] == 0
