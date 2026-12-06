"""Groq implementation of the AI quiz provider boundary."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

import httpx

from ai_quiz_generator.ai.deadline import call_within_timeout
from ai_quiz_generator.ai.provider import (
    AIProviderConfigurationError,
    AIProviderError,
    AIProviderRequestError,
    AIProviderResponseError,
)
from ai_quiz_generator.ai.quiz_request import (
    QUIZ_RESPONSE_SCHEMA,
    build_quiz_prompt,
)

DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"


class GroqProvider:
    """Generate structured quiz data with a model hosted on Groq."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str = DEFAULT_GROQ_MODEL,
        timeout: float = 30.0,
        http: Any | None = None,
    ) -> None:
        if not isinstance(api_key, str) or not api_key.strip():
            raise AIProviderConfigurationError("Groq API key must be a nonempty string")
        if not isinstance(model, str) or not model.strip():
            raise AIProviderConfigurationError("Groq model must be a nonempty string")
        if (
            isinstance(timeout, bool)
            or not isinstance(timeout, (int, float))
            or timeout <= 0
        ):
            raise AIProviderConfigurationError("Groq timeout must be positive")

        self._api_key = api_key.strip()
        self._model = model.strip()
        self._timeout = float(timeout)
        # IPv4 only: some routers drop IPv6 and every request stalls ~45s.
        self._http = http or httpx.Client(
            transport=httpx.HTTPTransport(local_address="0.0.0.0")
        )

    def generate_quiz(self, source: str, mode: str) -> Mapping[str, Any]:
        prompt = build_quiz_prompt(source, mode)

        try:
            response = call_within_timeout(
                lambda: self._http.post(
                    GROQ_CHAT_URL,
                    headers={"Authorization": f"Bearer {self._api_key}"},
                    json={
                        "model": self._model,
                        "messages": [{"role": "user", "content": prompt}],
                        "response_format": {
                            "type": "json_schema",
                            "json_schema": {
                                "name": "quiz",
                                "strict": True,
                                "schema": QUIZ_RESPONSE_SCHEMA,
                            },
                        },
                        "reasoning_effort": "low",
                        "max_completion_tokens": 4096,
                        "temperature": 0.3,
                    },
                    timeout=self._timeout,
                ),
                self._timeout,
                "Groq",
            )
        except AIProviderError:
            raise
        except Exception as exc:
            raise self._request_error(exc) from exc

        status = getattr(response, "status_code", None)
        if status != 200:
            raise self._status_error(status)

        try:
            output_text = response.json()["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise AIProviderResponseError("Groq returned an unexpected response") from exc
        if not isinstance(output_text, str) or not output_text.strip():
            raise AIProviderResponseError("Groq returned an empty response")

        try:
            data = json.loads(output_text)
        except json.JSONDecodeError as exc:
            raise AIProviderResponseError("Groq returned invalid JSON") from exc

        if not isinstance(data, Mapping):
            raise AIProviderResponseError("Groq response must be a JSON object")
        return data

    @staticmethod
    def _status_error(status: object) -> AIProviderRequestError:
        """Translate HTTP failures without displaying remote messages or credentials."""
        messages = {
            400: "Groq rejected the request. Check GROQ_MODEL.",
            401: "Groq rejected the API key. Check GROQ_API_KEY in .env or your environment.",
            403: "Groq denied access. Check the key's permissions.",
            404: "The Groq model was not found. Check GROQ_MODEL.",
            408: "Groq request timed out. Please try again later.",
            413: "The lecture is too long for Groq's free tier.",
            429: "Groq rate limit reached. Wait a minute and try again.",
        }
        if status in messages:
            return AIProviderRequestError(
                messages[status],
                retryable=status in {408, 429},
                status_code=status,
            )
        if isinstance(status, int) and status >= 500:
            return AIProviderRequestError(
                "Groq is temporarily unavailable. Try again later.",
                retryable=True,
                status_code=status,
            )
        return AIProviderRequestError("Groq could not generate the quiz.")

    @staticmethod
    def _request_error(error: Exception) -> AIProviderRequestError:
        if isinstance(error, (TimeoutError, httpx.TimeoutException)):
            return AIProviderRequestError(
                "Groq request timed out. Please try again later.", retryable=True
            )
        if isinstance(error, (ConnectionError, httpx.ConnectError)):
            return AIProviderRequestError(
                "Could not connect to Groq. Check your internet connection.",
                retryable=True,
            )
        return AIProviderRequestError("Groq could not generate the quiz.")
