from collections.abc import Mapping
from typing import Any

import pytest

from ai_quiz_generator.ai.provider import (
    AIProviderError,
    AIProviderRequestError,
    AIProviderResponseError,
)
from ai_quiz_generator.ai.retrying_provider import RetryingProvider


def require_questions(payload: Mapping[str, Any]) -> None:
    if not payload.get("questions"):
        raise ValueError("quiz has no questions")


class SequenceProvider:
    """Return or raise the given outcomes in order, one per call."""

    def __init__(self, *outcomes: object) -> None:
        self.outcomes = list(outcomes)
        self.calls = 0

    def generate_quiz(self, source: str, mode: str) -> Mapping[str, Any]:
        self.calls += 1
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


GOOD = {"topic": "Python", "questions": ["q"]}
INVALID = {"topic": "Python", "questions": []}


def retrying(provider: SequenceProvider, **kwargs: Any) -> RetryingProvider:
    return RetryingProvider(provider, validate=require_questions, **kwargs)


def test_valid_output_is_returned_without_retry() -> None:
    provider = SequenceProvider(GOOD)

    assert retrying(provider).generate_quiz("Python", "topic") == GOOD
    assert provider.calls == 1


def test_invalid_quiz_is_requested_again() -> None:
    provider = SequenceProvider(INVALID, GOOD)

    assert retrying(provider).generate_quiz("Python", "topic") == GOOD
    assert provider.calls == 2


def test_unusable_response_is_requested_again() -> None:
    provider = SequenceProvider(AIProviderResponseError("invalid JSON"), GOOD)

    assert retrying(provider).generate_quiz("Python", "topic") == GOOD
    assert provider.calls == 2


def test_invalid_quiz_becomes_response_error_after_last_attempt() -> None:
    provider = SequenceProvider(INVALID, INVALID)

    with pytest.raises(AIProviderResponseError, match="invalid quiz: quiz has no questions"):
        retrying(provider).generate_quiz("Python", "topic")
    assert provider.calls == 2


@pytest.mark.parametrize(
    "error",
    [
        AIProviderRequestError("Gemini quota or rate limit reached.", retryable=True),
        AIProviderRequestError("Gemini rejected the API key."),
    ],
)
def test_request_failures_are_not_retried(error: AIProviderError) -> None:
    provider = SequenceProvider(error, GOOD)

    with pytest.raises(type(error)):
        retrying(provider).generate_quiz("Python", "topic")
    assert provider.calls == 1


@pytest.mark.parametrize("attempts", [0, True])
def test_attempts_must_be_a_positive_integer(attempts: object) -> None:
    with pytest.raises(ValueError, match="attempts"):
        retrying(SequenceProvider(), attempts=attempts)
