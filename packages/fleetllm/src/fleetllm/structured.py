"""JSON fence stripping, extraction, and 1-turn validation repair (zero dependencies)."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import TypeVar

from fleetllm.core import Completion

T = TypeVar("T")


def strip_fence(text: str) -> str:
    """Strip a single outer markdown code fence when present."""
    stripped = text.strip()
    if stripped.startswith("```"):
        newline = stripped.find("\n")
        stripped = stripped[newline + 1 :].strip() if newline >= 0 else stripped[3:].strip()
    if stripped.endswith("```"):
        stripped = stripped[:-3].rstrip()
    return stripped


def extract_json(text: str) -> str:
    """Extract the first complete JSON object or array from an LLM reply.

    Raises ``ValueError`` when no valid JSON container is found.
    """
    stripped = strip_fence(text)
    starts = [idx for opener in ("{", "[") if (idx := stripped.find(opener)) >= 0]
    if not starts:
        raise ValueError("LLM response contained no JSON object or array")
    candidate = stripped[min(starts) :]
    try:
        _value, consumed = json.JSONDecoder().raw_decode(candidate)
    except json.JSONDecodeError as exc:
        raise ValueError(f"LLM response contained invalid JSON: {exc.msg}") from None
    return candidate[:consumed]


def validated(
    call: Callable[[str], Completion],
    prompt: str,
    validate: Callable[[str], T],
    *,
    max_repairs: int = 1,
) -> tuple[T, list[Completion]]:
    """Run ``call(prompt)`` and parse with ``validate(extract_json(reply))``.

    Retries up to ``max_repairs`` times on ``ValueError`` (covering ``json.JSONDecodeError`` and
    Pydantic v2 ``ValidationError`` with zero dependencies). Returns ``(parsed, completions)``.
    """
    if max_repairs < 0:
        raise ValueError("max_repairs must be non-negative")
    completions: list[Completion] = []
    current_prompt = prompt
    for attempt in range(max_repairs + 1):
        completion = call(current_prompt)
        completions.append(completion)
        try:
            raw_json = extract_json(completion.text)
            return validate(raw_json), completions
        except ValueError as exc:
            if attempt >= max_repairs:
                raise
            current_prompt = (
                f"{prompt}\n\nYour previous response failed JSON schema validation:\n"
                f"{exc}\nReturn ONLY valid corrected JSON."
            )
    raise AssertionError("unreachable")
