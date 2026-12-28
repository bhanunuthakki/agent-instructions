"""Core value types, safe error taxonomy, and subscription-CLI environment isolation.

No function in ``fleetllm`` accepts an API key or makes metered HTTP calls.
"""

from __future__ import annotations

import contextlib
import hashlib
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum

# Denylist of metered API keys and reroute overrides stripped from every CLI child.
# Denylist (not allowlist) preserves Windows variables such as SYSTEMROOT and APPDATA.
DROP_ENV: tuple[str, ...] = (
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_AUTH_TOKEN",
    "ANTHROPIC_BASE_URL",
    "ANTHROPIC_BEDROCK_BASE_URL",
    "ANTHROPIC_CUSTOM_HEADERS",
    "ANTHROPIC_FOUNDRY_API_KEY",
    "ANTHROPIC_FOUNDRY_BASE_URL",
    "ANTHROPIC_MODEL",
    "ANTHROPIC_VERTEX_PROJECT_ID",
    "AWS_BEARER_TOKEN_BEDROCK",
    "CLAUDE_API_KEY",
    "CLAUDE_CODE_USE_BEDROCK",
    "CLAUDE_CODE_USE_FOUNDRY",
    "CLAUDE_CODE_USE_VERTEX",
    "CODEX_API_KEY",
    "FMP_API_KEY",
    "GEMINI_API_KEY",
    "GEMINI_BASE_URL",
    "GH_TOKEN",
    "GITHUB_TOKEN",
    "GOOGLE_API_KEY",
    "GOOGLE_APPLICATION_CREDENTIALS",
    "GOOGLE_CLOUD_PROJECT",
    "GOOGLE_GEMINI_BASE_URL",
    "GOOGLE_GENAI_USE_VERTEXAI",
    "LINEAR_API_KEY",
    "OPENAI_API_KEY",
    "OPENAI_BASE_URL",
    "OPENROUTER_API_KEY",
    "PLAID_SECRET",
    "SNAPTRADE_CONSUMER_KEY",
    "TMDB_API_KEY",
)
_DROP_SUFFIXES: tuple[str, ...] = ("_API_KEY", "_SECRET", "_SECRET_KEY", "_AUTH_TOKEN")
_QUOTA_RE = re.compile(
    r"usage limit|limit will reset|weekly limit|5-hour limit|out of extra usage|quota"
    r"|rate limit|resource_exhausted|\b429\b",
    re.IGNORECASE,
)
_AUTH_RE = re.compile(
    r"authentication|oauth token|token has expired|invalid api key|/login|not logged in"
    r"|credit balance|unauthorized|\bsign in\b",
    re.IGNORECASE,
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


def _is_dropped(name: str) -> bool:
    upper = name.upper()
    return upper in DROP_ENV or upper.endswith(_DROP_SUFFIXES)


def child_env(environ: Mapping[str, str] | None = None) -> dict[str, str]:
    """Return a child environment without provider keys, secrets, or reroute vars."""
    source = os.environ if environ is None else environ
    return {k: v for k, v in source.items() if not _is_dropped(k)}


def sha256_text(text: str) -> str:
    """Return the hex SHA-256 digest of a UTF-8 string."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def classify_reason(text: str, default: Reason) -> Reason:
    """Classify CLI stderr/result text into a safe, non-sensitive error reason."""
    if _QUOTA_RE.search(text):
        return Reason.QUOTA
    if _AUTH_RE.search(text):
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


def validate_request(
    prompt: str, *, model: str, timeout_s: int, effort: str | None, efforts: Collection[str]
) -> None:
    """Raise ``ValueError`` for request arguments no subscription CLI should receive."""
    if not prompt.strip():
        raise ValueError("prompt must not be empty")
    if not model.strip() or model.strip().startswith("-"):
        raise ValueError("model must be explicitly specified and must not start with '-'")
    if timeout_s <= 0:
        raise ValueError("timeout_s must be positive")
    if effort is not None and effort not in efforts:
        raise ValueError(f"effort must be one of {sorted(efforts)}")


def _kill_tree(proc: subprocess.Popen[str]) -> None:
    """Kill a CLI child and its descendants, then reap the child."""
    with contextlib.suppress(OSError, subprocess.TimeoutExpired):
        if sys.platform == "win32":
            taskkill = ["taskkill", "/PID", str(proc.pid), "/T", "/F"]
            subprocess.run(taskkill, capture_output=True, check=False, timeout=5)
        else:
            os.killpg(proc.pid, signal.SIGKILL)
    with contextlib.suppress(OSError):
        proc.kill()
    proc.wait()


def run_cli(
    argv: Sequence[str],
    *,
    model: str,
    transport: str,
    timeout_s: int,
    stdin_text: str | None = None,
) -> tuple[subprocess.CompletedProcess[str], int]:
    """Run a subscription CLI in an empty temp dir with ``child_env()`` isolation."""
    start = time.monotonic()

    def failure(reason: Reason) -> LLMError:
        elapsed = int((time.monotonic() - start) * 1000)
        return LLMError(reason, model=model, transport=transport, elapsed_ms=elapsed)

    with tempfile.TemporaryDirectory(prefix="fleetllm_", ignore_cleanup_errors=True) as cwd:
        try:
            proc = subprocess.Popen(
                list(argv),
                stdin=subprocess.DEVNULL if stdin_text is None else subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=cwd,
                env=child_env(),
                text=True,
                encoding="utf-8",
                errors="replace",
                start_new_session=(os.name == "posix"),
            )
        except OSError:
            raise failure(Reason.SPAWN) from None
        with proc:
            try:
                stdout, stderr = proc.communicate(stdin_text, timeout=timeout_s)
            except subprocess.TimeoutExpired:
                _kill_tree(proc)
                raise failure(Reason.TIMEOUT) from None
            except BaseException:
                # The child has its own session, so Ctrl-C reaches only this process.
                _kill_tree(proc)
                raise
    done = subprocess.CompletedProcess(list(argv), proc.returncode, stdout, stderr)
    return done, int((time.monotonic() - start) * 1000)
