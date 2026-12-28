"""Subscription Antigravity ``agy`` CLI transport (zero metered API paths)."""

from __future__ import annotations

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
    validate_request,
)
from fleetllm.structured import extract_object

TRANSPORT = "subscription_agy"
_EFFORTS: frozenset[str] = frozenset({"none", "low", "medium", "high", "xhigh", "max"})


def complete(
    prompt: str,
    *,
    model: str,
    timeout_s: int = 600,
    add_dirs: Sequence[str | Path] = (),
    effort: str | None = None,
) -> Completion:
    """Execute one prompt, delivered on stdin, via subscription ``agy --output-format json``."""
    validate_request(prompt, model=model, timeout_s=timeout_s, effort=effort, efforts=_EFFORTS)
    text_dirs = [text for raw_dir in add_dirs if (text := str(raw_dir).strip())]
    if any(text.startswith("-") for text in text_dirs):
        raise ValueError("add_dirs entries must not start with '-'")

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
        "--no-server",
        "--sandbox",
        "--print-timeout",
        f"{timeout_s}s",
    ]
    if effort is not None:
        argv.extend(["--effort", effort])
    # Resolve before spawning: the child runs in an empty temp dir, not the caller's cwd.
    for resolved in dict.fromkeys(str(Path(text).resolve()) for text in text_dirs):
        argv.extend(["--add-dir", resolved])

    proc, elapsed_ms = run_cli(
        argv, model=model, transport=TRANSPORT, timeout_s=timeout_s + 30, stdin_text=prompt
    )
    if proc.returncode != 0:
        seen = f"{proc.stdout}\n{proc.stderr}"
        raise LLMError(
            classify_reason(seen, Reason.EXIT_ERROR),
            model=model,
            transport=TRANSPORT,
            elapsed_ms=elapsed_ms,
            exit_code=proc.returncode,
        )
    body = extract_object(proc.stdout)
    if not body:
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
        cost_usd=None,
        prompt_sha256=sha256_text(prompt),
        response_sha256=sha256_text(text),
    )
