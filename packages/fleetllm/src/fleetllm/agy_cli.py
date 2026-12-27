"""Subscription Antigravity ``agy -p`` CLI transport (zero metered API paths)."""

from __future__ import annotations

import json
import shutil
from collections.abc import Sequence
from pathlib import Path
from typing import Any, cast

from fleetllm.core import (
    Completion,
    LLMError,
    Reason,
    classify_reason,
    run_cli,
    safe_int,
    sha256_text,
)

TRANSPORT = "subscription_agy"


def _parse_envelope(stdout: str) -> dict[str, Any] | None:
    stripped = stdout.strip()
    if not stripped:
        return None
    for candidate in (stripped, stripped[stripped.find("{") : stripped.rfind("}") + 1]):
        if not candidate:
            continue
        try:
            parsed: object = json.loads(candidate)
        except ValueError:
            continue
        if isinstance(parsed, dict):
            return cast(dict[str, Any], parsed)
    return None


def complete(
    prompt: str,
    *,
    model: str,
    timeout_s: int = 600,
    add_dirs: Sequence[str | Path] = (),
) -> Completion:
    """Execute one prompt via subscription ``agy --output-format json -p <prompt>``."""
    if not prompt.strip():
        raise ValueError("prompt must not be empty")
    if not model.strip():
        raise ValueError("model must be explicitly specified")
    if timeout_s <= 0:
        raise ValueError("timeout_s must be positive")

    binary = shutil.which("agy")
    if binary is None:
        raise LLMError(Reason.NO_CLI, model=model, transport=TRANSPORT)

    argv = [
        binary,
        "--model",
        model,
        "--output-format",
        "json",
        "--disable-slash-commands",
        "--print-timeout",
        f"{timeout_s}s",
    ]
    seen_dirs: list[str] = []
    for raw_dir in add_dirs:
        text_dir = str(raw_dir).strip()
        if text_dir and text_dir not in seen_dirs:
            seen_dirs.append(text_dir)
            argv.extend(["--add-dir", text_dir])
    argv.extend(["-p", prompt])

    proc, elapsed_ms = run_cli(argv, model=model, transport=TRANSPORT, timeout_s=timeout_s + 30)
    if proc.returncode != 0:
        seen = f"{proc.stdout}\n{proc.stderr}"
        raise LLMError(
            classify_reason(seen, Reason.EXIT_ERROR),
            model=model,
            transport=TRANSPORT,
            elapsed_ms=elapsed_ms,
            exit_code=proc.returncode,
        )
    body = _parse_envelope(proc.stdout)
    if body is None:
        raise LLMError(Reason.BAD_OUTPUT, model=model, transport=TRANSPORT, elapsed_ms=elapsed_ms)
    if str(body.get("status", "")).upper() != "SUCCESS":
        seen = f"{body.get('error', '')}\n{body.get('message', '')}\n{proc.stderr}"
        raise LLMError(
            classify_reason(seen, Reason.BAD_OUTPUT),
            model=model,
            transport=TRANSPORT,
            elapsed_ms=elapsed_ms,
        )
    raw_resp = body.get("response")
    if not isinstance(raw_resp, str):
        raise LLMError(Reason.BAD_OUTPUT, model=model, transport=TRANSPORT, elapsed_ms=elapsed_ms)
    text = raw_resp.strip()
    if not text:
        raise LLMError(Reason.EMPTY_ANSWER, model=model, transport=TRANSPORT, elapsed_ms=elapsed_ms)

    raw_usage = body.get("usage")
    usage = cast(dict[str, Any], raw_usage) if isinstance(raw_usage, dict) else {}
    return Completion(
        text=text,
        model=model,
        transport=TRANSPORT,
        elapsed_ms=elapsed_ms,
        input_tokens=safe_int(usage.get("input_tokens")),
        cached_input_tokens=safe_int(usage.get("cache_read_tokens")),
        output_tokens=safe_int(usage.get("output_tokens")),
        reasoning_output_tokens=safe_int(usage.get("thinking_tokens")),
        cost_usd=0.0,
        prompt_sha256=sha256_text(prompt),
        response_sha256=sha256_text(text),
    )
