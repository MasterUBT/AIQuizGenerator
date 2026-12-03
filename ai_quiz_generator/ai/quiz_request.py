"""Prompt and response schema shared by every AI quiz provider."""

from __future__ import annotations

from typing import Any

QUIZ_RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "topic": {
            "type": "string",
            "description": "A concise title for the quiz topic.",
        },
        "questions": {
            "type": "array",
            "description": "Exactly ten multiple-choice questions.",
            "minItems": 10,
            "maxItems": 10,
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer", "minimum": 1},
                    "text": {
                        "type": "string",
                        "description": "The question text.",
                    },
                    "options": {
                        "type": "object",
                        "properties": {
                            "A": {"type": "string"},
                            "B": {"type": "string"},
                            "C": {"type": "string"},
                            "D": {"type": "string"},
                        },
                        "required": ["A", "B", "C", "D"],
                        "additionalProperties": False,
                    },
                    "correct_answer": {
                        "type": "string",
                        "enum": ["A", "B", "C", "D"],
                    },
                    "explanation": {
                        "type": "string",
                        "description": "A concise explanation of the correct answer.",
                    },
                },
                "required": [
                    "id",
                    "text",
                    "options",
                    "correct_answer",
                    "explanation",
                ],
                "additionalProperties": False,
            },
        },
    },
    "required": ["topic", "questions"],
    "additionalProperties": False,
}


def build_quiz_prompt(source: str, mode: str) -> str:
    """Return the instructions every provider sends to its model."""
    if mode == "topic":
        return (
            "Create a clear, educational ten-question multiple-choice quiz "
            f"about this topic: {source}\n"
            "Use distinct questions, plausible distractors, and concise explanations."
        )
    if mode == "lecture":
        return (
            "Create a clear, educational ten-question multiple-choice quiz based "
            "only on the lecture content below. Use distinct questions, plausible "
            f"distractors, and concise explanations.\n\nLecture:\n{source}"
        )
    raise ValueError("mode must be 'topic' or 'lecture'")
