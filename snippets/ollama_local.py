"""Dormant local Ollama HTTP client (stdlib-only, own-network guarded).

This module is intentionally **not** wired into ``fleetllm.policy`` default routes.
Use it only when a project explicitly opts into local open-weight inference (e.g., on
Apple Silicon via Ollama, optionally bridged across a private tailnet with
``tailscale serve --bg --tcp 11434 tcp://127.0.0.1:11434``).

Safety guarantees:
- Stdlib only (``urllib.request``); no third-party dependencies and no API keys.
- Own-network guard refuses any endpoint outside loopback (``localhost``, ``127.0.0.0/8``,
  ``::1``) or Tailscale CGNAT (``100.64.0.0/10``).
- ``OllamaError`` carries only safe reason codes and timings—never prompts or responses.
"""

from __future__ import annotations

import ipaddress
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

TRANSPORT = "ollama_local"
PREFIX = "ollama:"
DEFAULT_URL = "http://127.0.0.1:11434"
URL_ENV = "OLLAMA_URL"
DEFAULT_MODEL = "qwen3.8:27b"
DEFAULT_MAX_PROMPT_CHARS = 80_000

_TAILSCALE_NET = ipaddress.ip_network("100.64.0.0/10")
_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)

# Callable matching ``(request, timeout_s) -> (status_code, body_bytes)`` for testing.
Sender = Callable[[urllib.request.Request, int], tuple[int, bytes]]


class OllamaError(RuntimeError):
    """Typed local-Ollama transport failure (never embeds prompt or response text)."""

    def __init__(
        self,
        reason: str,
        *,
        model: str,
        transport: str = TRANSPORT,
        elapsed_ms: int = 0,
    ) -> None:
        super().__init__(reason)
        self.reason = reason
        self.model = model
        self.transport = transport
        self.elapsed_ms = elapsed_ms


@dataclass(frozen=True)
class OllamaCompletion:
    text: str
    model: str
    transport: str = TRANSPORT
    elapsed_ms: int = 0
    input_tokens: int | None = None
    output_tokens: int | None = None
    cost_usd: float = 0.0


def is_ollama(model: str) -> bool:
    """Return True when ``model`` carries the ``ollama:`` prefix."""
    return model.startswith(PREFIX)


def strip_prefix(model: str) -> str:
    """Strip an optional ``ollama:`` prefix to obtain the raw Ollama model tag."""
    return model.removeprefix(PREFIX)


def resolve_url(override: str | None = None, *, env_var: str = URL_ENV) -> str:
    """Resolve the local Ollama base URL from ``override``, ``env_var``, or loopback."""
    raw = (override if override is not None else os.environ.get(env_var, "")).strip()
    return (raw or DEFAULT_URL).rstrip("/")


def assert_own_network(url: str, *, model: str = DEFAULT_MODEL) -> str:
    """Allow only http(s) URLs targeting loopback or Tailscale CGNAT (100.64.0.0/10)."""
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").strip().lower()
    if parsed.scheme not in {"http", "https"} or not host:
        raise OllamaError("not_own_network", model=model)
    if host == "localhost":
        return url.rstrip("/")
    try:
        addr = ipaddress.ip_address(host)
    except ValueError:
        raise OllamaError("not_own_network", model=model) from None
    if addr.is_loopback or (
        isinstance(addr, ipaddress.IPv4Address) and addr in _TAILSCALE_NET
    ):
        return url.rstrip("/")
    raise OllamaError("not_own_network", model=model)


def strip_thinking(text: str) -> str:
    """Strip ``<think>...</think>`` blocks (and any leading unclosed ``...</think>``)."""
    cleaned = _THINK_RE.sub("", text)
    if "</think>" in cleaned:
        cleaned = cleaned.rsplit("</think>", 1)[-1]
    return cleaned.strip()


def _safe_int(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return int(value)


def _default_send(req: urllib.request.Request, timeout_s: int) -> tuple[int, bytes]:
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        return int(getattr(resp, "status", 200)), resp.read()


def complete(
    prompt: str,
    *,
    model: str = DEFAULT_MODEL,
    base_url: str | None = None,
    timeout_s: int = 600,
    max_prompt_chars: int = DEFAULT_MAX_PROMPT_CHARS,
    temperature: float = 0.0,
    num_ctx: int | None = None,
    send: Sender | None = None,
) -> OllamaCompletion:
    """Send a single non-streaming chat completion to a local/tailnet Ollama server."""
    tag = strip_prefix(model).strip()
    if not tag:
        raise ValueError("model must not be empty")
    recorded = model if is_ollama(model) else f"{PREFIX}{tag}"
    if not prompt.strip():
        raise ValueError("prompt must not be empty")
    if timeout_s <= 0:
        raise ValueError("timeout_s must be positive")
    if len(prompt) > max_prompt_chars:
        raise OllamaError("prompt_too_long", model=recorded)

    root = assert_own_network(resolve_url(base_url), model=recorded)
    options: dict[str, Any] = {"temperature": temperature}
    if num_ctx is not None:
        options["num_ctx"] = num_ctx
    payload = json.dumps(
        {
            "model": tag,
            "stream": False,
            "messages": [{"role": "user", "content": prompt}],
            "options": options,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{root}/api/chat",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    sender = send or _default_send
    start = time.monotonic()

    def elapsed() -> int:
        return int((time.monotonic() - start) * 1000)

    try:
        status, raw_body = sender(req, timeout_s)
    except urllib.error.HTTPError as exc:
        reason = "model_not_found" if exc.code == 404 else f"http_{exc.code}"
        raise OllamaError(reason, model=recorded, elapsed_ms=elapsed()) from None
    except TimeoutError:
        raise OllamaError("timeout", model=recorded, elapsed_ms=elapsed()) from None
    except (urllib.error.URLError, OSError):
        raise OllamaError(
            "ollama_unreachable", model=recorded, elapsed_ms=elapsed()
        ) from None

    if status == 404:
        raise OllamaError("model_not_found", model=recorded, elapsed_ms=elapsed())
    if status != 200:
        raise OllamaError(f"http_{status}", model=recorded, elapsed_ms=elapsed())

    try:
        body: Any = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise OllamaError("bad_output", model=recorded, elapsed_ms=elapsed()) from None
    if not isinstance(body, dict):
        raise OllamaError("bad_output", model=recorded, elapsed_ms=elapsed())
    if body.get("done_reason") == "length":
        raise OllamaError("answer_cut_off", model=recorded, elapsed_ms=elapsed())

    message = body.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, str):
        raise OllamaError("bad_output", model=recorded, elapsed_ms=elapsed())
    text = strip_thinking(content)
    if not text:
        raise OllamaError("empty_answer", model=recorded, elapsed_ms=elapsed())

    return OllamaCompletion(
        text=text,
        model=recorded,
        transport=TRANSPORT,
        elapsed_ms=elapsed(),
        input_tokens=_safe_int(body.get("prompt_eval_count")),
        output_tokens=_safe_int(body.get("eval_count")),
        cost_usd=0.0,
    )
