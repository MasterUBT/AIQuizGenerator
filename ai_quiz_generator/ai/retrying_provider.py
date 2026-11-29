"""Request a new answer from the same provider when its output is unusable."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from ai_quiz_generator.ai.provider import AIProvider, AIProviderResponseError

DEFAULT_ATTEMPTS = 2


class RetryingProvider:
    """Retry one provider on unusable output; request failures are passed on unchanged."""

    def __init__(
        self,
        provider: AIProvider,
        *,
        validate: Callable[[Mapping[str, Any]], object],
        attempts: int = DEFAULT_ATTEMPTS,
    ) -> None:
        if isinstance(attempts, bool) or not isinstance(attempts, int) or attempts < 1:
            raise ValueError("attempts must be a positive integer")
        self._provider = provider
        self._validate = validate
        self._attempts = attempts

    def generate_quiz(self, source: str, mode: str) -> Mapping[str, Any]:
        for attempt in range(1, self._attempts + 1):
            try:
                return self._generate_once(source, mode)
            except AIProviderResponseError:
                if attempt == self._attempts:
                    raise

    def _generate_once(self, source: str, mode: str) -> Mapping[str, Any]:
        payload = self._provider.generate_quiz(source, mode)
        try:
            self._validate(payload)
        except (TypeError, ValueError, KeyError) as exc:
            raise AIProviderResponseError(f"The AI returned an invalid quiz: {exc}") from exc
        return payload
