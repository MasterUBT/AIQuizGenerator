import json
import threading
import time
from typing import Any

import httpx
import pytest

from ai_quiz_generator.ai.groq_provider import GROQ_CHAT_URL, GroqProvider
from ai_quiz_generator.ai.provider import (
    AIProviderConfigurationError,
    AIProviderRequestError,
    AIProviderResponseError,
)
from ai_quiz_generator.ai.quiz_request import QUIZ_RESPONSE_SCHEMA


def valid_payload() -> dict[str, Any]:
    return {
        "topic": "Python",
        "questions": [
            {
                "id": question_id,
                "text": f"Question {question_id}?",
                "options": {"A": "One", "B": "Two", "C": "Three", "D": "Four"},
                "correct_answer": "A",
                "explanation": "A is correct.",
            }
            for question_id in range(1, 11)
        ],
    }


class FakeResponse:
    def __init__(self, status_code: int = 200, body: object = None) -> None:
        self.status_code = status_code
        self.body = body

    def json(self) -> object:
        if isinstance(self.body, Exception):
            raise self.body
        return self.body


def chat_body(content: object) -> dict[str, Any]:
    return {"choices": [{"message": {"content": content}}]}


class RecordingHttp:
    def __init__(
        self, response: FakeResponse | None = None, error: Exception | None = None
    ) -> None:
        self.response = response
        self.error = error
        self.calls: list[dict[str, Any]] = []

    def post(self, url: str, **kwargs: Any) -> FakeResponse | None:
        self.calls.append({"url": url, **kwargs})
        if self.error is not None:
            raise self.error
        return self.response


def provider_for(http: Any, **kwargs: Any) -> GroqProvider:
    return GroqProvider(api_key="test-key", http=http, **kwargs)


def test_groq_provider_requests_strict_structured_json() -> None:
    http = RecordingHttp(FakeResponse(body=chat_body(json.dumps(valid_payload()))))

    result = provider_for(http, model="test-model", timeout=12).generate_quiz(
        "Python", "topic"
    )

    assert result["topic"] == "Python"
    [call] = http.calls
    assert call["url"] == GROQ_CHAT_URL
    assert call["headers"] == {"Authorization": "Bearer test-key"}
    assert call["timeout"] == 12.0
    assert call["json"]["model"] == "test-model"
    assert "Python" in call["json"]["messages"][0]["content"]
    assert call["json"]["response_format"] == {
        "type": "json_schema",
        "json_schema": {"name": "quiz", "strict": True, "schema": QUIZ_RESPONSE_SCHEMA},
    }


def test_groq_provider_uses_lecture_prompt() -> None:
    http = RecordingHttp(FakeResponse(body=chat_body(json.dumps(valid_payload()))))

    provider_for(http).generate_quiz("Classes and objects", "lecture")

    content = http.calls[0]["json"]["messages"][0]["content"]
    assert "only on the lecture content" in content
    assert "Classes and objects" in content


@pytest.mark.parametrize(
    ("body", "message"),
    [
        (chat_body(None), "empty response"),
        (chat_body("   "), "empty response"),
        (chat_body("not-json"), "invalid JSON"),
        (chat_body("[]"), "JSON object"),
        ({"choices": []}, "unexpected response"),
        (ValueError("not json"), "unexpected response"),
    ],
)
def test_groq_provider_rejects_unusable_responses(body: object, message: str) -> None:
    http = RecordingHttp(FakeResponse(body=body))

    with pytest.raises(AIProviderResponseError, match=message):
        provider_for(http).generate_quiz("Python", "topic")


@pytest.mark.parametrize(
    ("status", "message", "retryable"),
    [
        (400, "rejected the request", False),
        (401, "rejected the API key", False),
        (404, "model was not found", False),
        (413, "too long", False),
        (429, "rate limit", True),
        (503, "temporarily unavailable", True),
        (418, "could not generate", False),
    ],
)
def test_groq_http_errors_have_safe_actionable_messages(
    status: int, message: str, retryable: bool
) -> None:
    http = RecordingHttp(FakeResponse(status, {"error": {"message": "secret-key"}}))

    with pytest.raises(AIProviderRequestError, match=message) as caught:
        provider_for(http).generate_quiz("Python", "topic")

    assert caught.value.retryable is retryable
    assert "secret-key" not in str(caught.value)


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (httpx.ReadTimeout("secret-key"), "timed out"),
        (httpx.ConnectError("secret-key"), "internet connection"),
        (RuntimeError("secret-key"), "could not generate"),
    ],
)
def test_groq_network_errors_are_translated(error: Exception, message: str) -> None:
    with pytest.raises(AIProviderRequestError, match=message) as caught:
        provider_for(RecordingHttp(error=error)).generate_quiz("Python", "topic")

    assert "secret-key" not in str(caught.value)


class HangingHttp:
    def __init__(self) -> None:
        self.release = threading.Event()

    def post(self, url: str, **kwargs: Any) -> FakeResponse:
        self.release.wait(5)
        return FakeResponse(body=chat_body(json.dumps(valid_payload())))


def test_slow_groq_request_times_out_after_the_total_timeout() -> None:
    http = HangingHttp()

    started = time.monotonic()
    try:
        with pytest.raises(AIProviderRequestError, match="timed out") as caught:
            provider_for(http, timeout=0.05).generate_quiz("Python", "topic")
    finally:
        http.release.set()

    assert time.monotonic() - started < 1
    assert caught.value.retryable


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"api_key": " "}, "API key"),
        ({"api_key": "key", "model": ""}, "model"),
        ({"api_key": "key", "timeout": 0}, "timeout"),
    ],
)
def test_groq_provider_rejects_invalid_configuration(
    kwargs: dict[str, Any], message: str
) -> None:
    with pytest.raises(AIProviderConfigurationError, match=message):
        GroqProvider(http=RecordingHttp(), **kwargs)
