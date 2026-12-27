"""Core value types, safe error taxonomy, and subscription-CLI environment isolation.

No function in ``fleetllm`` accepts an API key or makes metered HTTP calls.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import tempfile
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum

# Denylist of metered API keys and reroute overrides stripped from every CLI child.
# Denylist (not allowlist) preserves Windows variables such as SYSTEMROOT and APPDATA.
DROP_ENV: tuple[str, ...] = (
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_AUTH_TOKEN",
    "ANTHROPIC_BASE_URL",
    "CLAUDE_API_KEY",
    "CLAUDE_CODE_USE_BEDROCK",
    "CLAUDE_CODE_USE_VERTEX",
    "GEMINI_API_KEY",
    "GOOGLE_API_KEY",
    "OPENROUTER_API_KEY",
    "OPENAI_API_KEY",
    "FMP_API_KEY",
)
_QUOTA_MARKERS: tuple[str, ...] = (
    "usage limit",
    "limit will reset",
    "weekly limit",
    "5-hour limit",
    "out of extra usage",
    "quota",
    "rate limit",
    "resource_exhausted",
    "429",
)
_AUTH_MARKERS: tuple[str, ...] = (
    "authentication",
    "oauth token",
    "token has expired",
    "invalid api key",
    "/login",
    "not logged in",
    "credit balance",
    "unauthorized",
    "sign in",
)


class Reason(StrEnum):
    QUOTA = "quota"
    AUTH = "auth"
    TIMEOUT = "timeout"
    SPAWN = "spawn"
    NO_CLI = "no_cli"
    BAD_OUTPUT = "bad_output"
    EMPTY_ANSWER = "empty_answer"
    EXIT_ERROR = "exit_error"


class LLMError(Exception):
    """Typed transport failure. Prompts, responses, and raw stderr never appear here."""

    def __init__(
        self,
        reason: Reason,
        *,
        model: str,
        transport: str,
        elapsed_ms: int = 0,
        exit_code: int | None = None,
        input_tokens: int | None = None,
        output_tokens: int | None = None,
        cost_usd: float | None = None,
    ) -> None:
        label = f"{reason.value}:{exit_code}" if exit_code is not None else reason.value
        super().__init__(label)
        self.reason = reason
        self.model = model
        self.transport = transport
        self.elapsed_ms = elapsed_ms
        self.exit_code = exit_code
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        self.cost_usd = cost_usd


@dataclass(frozen=True)
class Completion:
    text: str
    model: str
    transport: str
    elapsed_ms: int = 0
    input_tokens: int | None = None
    cached_input_tokens: int | None = None
    output_tokens: int | None = None
    reasoning_output_tokens: int | None = None
    cost_usd: float | None = None
    prompt_sha256: str = ""
    response_sha256: str = ""


def child_env(environ: Mapping[str, str] | None = None) -> dict[str, str]:
    """Return a child environment with all metered provider keys and reroute vars removed."""
    source = os.environ if environ is None else environ
    return {k: v for k, v in source.items() if k not in DROP_ENV}


def sha256_text(text: str) -> str:
    """Return the hex SHA-256 digest of a UTF-8 string."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def classify_reason(text: str, default: Reason) -> Reason:
    """Classify CLI stderr/result text into a safe, non-sensitive error reason."""
    lowered = text.lower()
    if any(marker in lowered for marker in _QUOTA_MARKERS):
        return Reason.QUOTA
    if any(marker in lowered for marker in _AUTH_MARKERS):
        return Reason.AUTH
    return default


def safe_int(value: object) -> int | None:
    """Convert a JSON numeric field to ``int``, rejecting booleans."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return int(value)


def safe_float(value: object) -> float | None:
    """Convert a JSON numeric field to ``float``, rejecting booleans."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def run_cli(
    argv: Sequence[str],
    *,
    model: str,
    transport: str,
    timeout_s: int,
    stdin_text: str | None = None,
) -> tuple[subprocess.CompletedProcess[str], int]:
    """Run a subscription CLI in an empty temp dir with ``DROP_ENV`` stripped."""
    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="fleetllm_", ignore_cleanup_errors=True) as cwd:
        try:
            proc = subprocess.run(
                list(argv),
                input=stdin_text,
                cwd=cwd,
                env=child_env(),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_s,
                check=False,
            )
        except subprocess.TimeoutExpired:
            elapsed = int((time.monotonic() - start) * 1000)
            raise LLMError(
                Reason.TIMEOUT, model=model, transport=transport, elapsed_ms=elapsed
            ) from None
        except OSError:
            elapsed = int((time.monotonic() - start) * 1000)
            raise LLMError(Reason.SPAWN, model=model, transport=transport, elapsed_ms=elapsed) from None
    return proc, int((time.monotonic() - start) * 1000)
