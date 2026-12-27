"""Subscription ``claude -p`` CLI transport (zero metered API paths)."""

from __future__ import annotations

import json
import shutil
import subprocess
from collections.abc import Sequence
from typing import Any, cast

from fleetllm.core import (
    Completion,
    LLMError,
    Reason,
    child_env,
    classify_reason,
    run_cli,
    safe_float,
    safe_int,
    sha256_text,
)

TRANSPORT = "subscription_cli"
_ALLOWED_WEB_TOOLS: frozenset[str] = frozenset({"WebSearch", "WebFetch"})
_FIXED_FLAGS: tuple[str, ...] = (
    "--output-format",
    "json",
    "--safe-mode",
    "--restricted",
    "--disable-slash-commands",
    "--no-session-persistence",
    "--no-chrome",
    "--permission-mode",
    "dontAsk",
    "--strict-mcp-config",
    "--mcp-config",
    '{"mcpServers":{}}',
    "--disallowedTools",
    "mcp__*",
    "--settings",
    '{"disableAllHooks":true}',
)


def signed_in(*, timeout_s: int = 60) -> bool:
    """Return True when ``claude auth status --json`` reports an active subscription login."""
    binary = shutil.which("claude")
    if binary is None:
        return False
    try:
        proc = subprocess.run(
            [binary, "auth", "status", "--json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
            env=child_env(),
            check=False,
        )
        payload: object = json.loads(proc.stdout)
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return False
    return isinstance(payload, dict) and cast(dict[str, Any], payload).get("loggedIn") is True


def complete(
    prompt: str,
    *,
    model: str,
    timeout_s: int = 600,
    allowed_tools: Sequence[str] = (),
) -> Completion:
    """Execute one prompt via subscription ``claude -p --output-format json``."""
    if not prompt.strip():
        raise ValueError("prompt must not be empty")
    if not model.strip():
        raise ValueError("model must be explicitly specified")
    if timeout_s <= 0:
        raise ValueError("timeout_s must be positive")
    tools = tuple(allowed_tools)
    if any(tool not in _ALLOWED_WEB_TOOLS for tool in tools):
        raise ValueError("Only explicit WebSearch and WebFetch tools are supported.")

    binary = shutil.which("claude")
    if binary is None:
        raise LLMError(Reason.NO_CLI, model=model, transport=TRANSPORT)

    argv = [binary, "-p", "--model", model, *_FIXED_FLAGS, "--tools", ",".join(tools)]
    if tools:
        argv.extend(["--allowedTools", ",".join(tools)])

    proc, elapsed_ms = run_cli(
        argv, model=model, transport=TRANSPORT, timeout_s=timeout_s, stdin_text=prompt
    )
    try:
        parsed: object = json.loads(proc.stdout)
    except ValueError:
        parsed = None
    body = cast(dict[str, Any], parsed) if isinstance(parsed, dict) else {}
    raw_result = body.get("result")
    if proc.returncode != 0 or body.get("is_error"):
        seen = (raw_result if isinstance(raw_result, str) else "") + "\n" + proc.stderr
        default = Reason.EXIT_ERROR if proc.returncode else Reason.BAD_OUTPUT
        raise LLMError(
            classify_reason(seen, default),
            model=model,
            transport=TRANSPORT,
            elapsed_ms=elapsed_ms,
            exit_code=proc.returncode or None,
        )
    if not isinstance(raw_result, str):
        raise LLMError(Reason.BAD_OUTPUT, model=model, transport=TRANSPORT, elapsed_ms=elapsed_ms)
    text = raw_result.strip()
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
        cached_input_tokens=safe_int(usage.get("cache_read_input_tokens")),
        output_tokens=safe_int(usage.get("output_tokens")),
        cost_usd=safe_float(body.get("total_cost_usd")),
        prompt_sha256=sha256_text(prompt),
        response_sha256=sha256_text(text),
    )
