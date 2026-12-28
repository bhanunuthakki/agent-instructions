"""Subscription ``claude -p`` CLI transport (zero metered API paths)."""

from __future__ import annotations

import json
import shutil
from collections.abc import Sequence
from typing import Any, cast

from fleetllm.core import (
    Completion,
    LLMError,
    Reason,
    classify_reason,
    run_cli,
    safe_float,
    safe_int,
    sha256_text,
    validate_request,
)

TRANSPORT = "subscription_cli"
_EFFORTS: frozenset[str] = frozenset({"low", "medium", "high", "xhigh", "max"})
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
    argv = [binary, "auth", "status", "--json"]
    try:
        proc, _elapsed_ms = run_cli(argv, model="", transport=TRANSPORT, timeout_s=timeout_s)
        payload: object = json.loads(proc.stdout)
    except (LLMError, ValueError):
        return False
    if not isinstance(payload, dict):
        return False
    status = cast(dict[str, Any], payload)
    plan = status.get("subscriptionType")
    has_plan = isinstance(plan, str) and bool(plan.strip())
    return status.get("loggedIn") is True and (
        has_plan or status.get("authMethod") == "claude.ai"
    )


def complete(
    prompt: str,
    *,
    model: str,
    timeout_s: int = 600,
    allowed_tools: Sequence[str] = (),
    effort: str | None = None,
) -> Completion:
    """Execute one prompt via subscription ``claude -p --output-format json``."""
    validate_request(prompt, model=model, timeout_s=timeout_s, effort=effort, efforts=_EFFORTS)
    tools = tuple(allowed_tools)
    if any(tool not in _ALLOWED_WEB_TOOLS for tool in tools):
        raise ValueError("Only explicit WebSearch and WebFetch tools are supported.")

    binary = shutil.which("claude")
    if binary is None:
        raise LLMError(Reason.NO_CLI, model=model, transport=TRANSPORT)

    argv = [binary, "-p", "--model", model, *_FIXED_FLAGS, "--tools", ",".join(tools)]
    if tools:
        argv.extend(["--allowedTools", ",".join(tools)])
    if effort is not None:
        argv.extend(["--effort", effort])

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
    input_tokens = safe_int(usage.get("input_tokens"))
    cache_creation = safe_int(usage.get("cache_creation_input_tokens"))
    if input_tokens is not None and cache_creation is not None:
        input_tokens += cache_creation
    served = body.get("model")
    return Completion(
        text=text,
        model=served.strip() if isinstance(served, str) and served.strip() else model,
        transport=TRANSPORT,
        elapsed_ms=elapsed_ms,
        input_tokens=input_tokens,
        cached_input_tokens=safe_int(usage.get("cache_read_input_tokens")),
        output_tokens=safe_int(usage.get("output_tokens")),
        cost_usd=safe_float(body.get("total_cost_usd")),
        prompt_sha256=sha256_text(prompt),
        response_sha256=sha256_text(text),
    )
