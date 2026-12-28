"""JSON fence stripping, extraction, and 1-turn validation repair (zero dependencies)."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from typing import Any, TypeVar, cast

from fleetllm.core import Completion

T = TypeVar("T")
_OPENER_RE = re.compile(r"[{\[]")
_OBJECT_START_RE = re.compile(r'[\[\s]*\{\s*"')
_REPAIR_REPLY_CHARS = 2000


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

    Bracketed prose (``[notes]``) is skipped, and an array without objects (``[1]``) is returned
    only when no object follows it. Raises ``ValueError`` when no valid JSON container is found.
    """
    stripped = strip_fence(text)
    decoder = json.JSONDecoder()
    plain_array: str | None = None
    pos = 0
    while (opener := _OPENER_RE.search(stripped, pos)) is not None:
        start = opener.start()
        try:
            value, pos = decoder.raw_decode(stripped, start)
        except json.JSONDecodeError as exc:
            # A broken object is a bad reply, not prose: never salvage one of its fragments.
            if _OBJECT_START_RE.match(stripped, start):
                raise ValueError(f"LLM response contained invalid JSON: {exc.msg}") from None
            pos = start + 1
            continue
        if isinstance(value, dict) or any(isinstance(item, dict) for item in value):
            return stripped[start:pos]
        plain_array = plain_array or stripped[start:pos]
    if plain_array is None:
        raise ValueError("LLM response contained no JSON object or array")
    return plain_array


def extract_object(text: str) -> dict[str, Any]:
    """Return the JSON object in an LLM reply, or an empty dict when there is none."""
    try:
        loaded: object = json.loads(extract_json(text))
    except ValueError:
        return {}
    return cast(dict[str, Any], loaded) if isinstance(loaded, dict) else {}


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
                f"{prompt}\n\nYour previous response failed JSON schema validation:\n{exc}\n\n"
                f"Your previous response was:\n{completion.text[:_REPAIR_REPLY_CHARS]}\n\n"
                "Return ONLY valid corrected JSON."
            )
    raise AssertionError("unreachable")
