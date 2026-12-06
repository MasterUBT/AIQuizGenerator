"""Limit how long a blocking provider request may take in total."""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Any, TypeVar

T = TypeVar("T")


def call_within_timeout(call: Callable[[], T], timeout: float, name: str) -> T:
    """Return ``call()``'s result, or raise ``TimeoutError`` after ``timeout`` seconds in total."""
    outcome: dict[str, Any] = {}

    def run() -> None:
        try:
            outcome["result"] = call()
        except Exception as exc:
            outcome["error"] = exc

    worker = threading.Thread(target=run, name=f"{name}-request", daemon=True)
    worker.start()
    worker.join(timeout)
    if worker.is_alive():
        raise TimeoutError(f"{name} did not respond within {timeout:g}s")
    if "error" in outcome:
        raise outcome["error"]
    return outcome["result"]
