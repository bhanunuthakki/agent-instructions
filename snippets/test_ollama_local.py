"""Unit tests for the dormant ``snippets.ollama_local`` helper."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

import pytest

from snippets import ollama_local


@pytest.mark.parametrize(
    ("url", "allowed"),
    [
        ("http://127.0.0.1:11434", True),
        ("http://localhost:11434", True),
        ("http://[::1]:11434", True),
        ("http://100.101.102.103:11434", True),
        ("http://192.168.1.50:11434", False),
        ("http://100.200.1.1:11434", False),
        ("http://mac.example.com:11434", False),
        ("ftp://127.0.0.1:11434", False),
    ],
)
def test_own_network_guard(url: str, allowed: bool) -> None:
    called: list[str] = []

    def fake_send(req: urllib.request.Request, _timeout: int) -> tuple[int, bytes]:
        called.append(req.full_url)
        return 200, json.dumps({"message": {"content": "ok"}}).encode("utf-8")

    if allowed:
        done = ollama_local.complete("ping", base_url=url, send=fake_send)
        assert done.text == "ok"
        assert called == [f"{url}/api/chat"]
    else:
        with pytest.raises(ollama_local.OllamaError, match="not_own_network"):
            ollama_local.complete("ping", base_url=url, send=fake_send)
        assert not called


@pytest.mark.parametrize(
    "prefix",
    ["<think>scratchpad</think>\n", "unclosed scratchpad\n</think>\n\n", ""],
)
def test_complete_parses_chat_and_strips_think(prefix: str) -> None:
    seen: dict[str, Any] = {}

    def fake_send(req: urllib.request.Request, timeout_s: int) -> tuple[int, bytes]:
        seen["url"] = req.full_url
        seen["timeout"] = timeout_s
        seen["body"] = json.loads((req.data or b"{}").decode("utf-8"))
        payload = {
            "message": {"role": "assistant", "content": f"{prefix}Final answer."},
            "prompt_eval_count": 42,
            "eval_count": 9,
        }
        return 200, json.dumps(payload).encode("utf-8")

    done = ollama_local.complete(
        "Say hello",
        model="ollama:qwen3:8b",
        base_url="http://127.0.0.1:11434",
        timeout_s=120,
        num_ctx=8192,
        send=fake_send,
    )
    assert done.text == "Final answer."
    assert done.model == "ollama:qwen3:8b"
    assert done.transport == ollama_local.TRANSPORT
    assert (done.input_tokens, done.output_tokens) == (42, 9)
    assert done.cost_usd == 0.0
    assert seen["url"] == "http://127.0.0.1:11434/api/chat"
    assert seen["timeout"] == 120
    assert seen["body"]["model"] == "qwen3:8b"
    assert seen["body"]["stream"] is False
    assert seen["body"]["options"] == {"temperature": 0.0, "num_ctx": 8192}


def test_error_paths_and_safe_messages() -> None:
    secret_prompt = "SENSITIVE-OWNER-NOTE"

    def cut(_req: urllib.request.Request, _timeout: int) -> tuple[int, bytes]:
        return 200, json.dumps(
            {"message": {"content": "[1"}, "done_reason": "length"}
        ).encode()

    def empty(_req: urllib.request.Request, _timeout: int) -> tuple[int, bytes]:
        return 200, json.dumps(
            {"message": {"content": "<think>only thought</think>"}}
        ).encode()

    def missing(_req: urllib.request.Request, _timeout: int) -> tuple[int, bytes]:
        return 404, b"{}"

    def down(_req: urllib.request.Request, _timeout: int) -> tuple[int, bytes]:
        raise urllib.error.URLError("connection refused")

    def timed_out(_req: urllib.request.Request, _timeout: int) -> tuple[int, bytes]:
        raise TimeoutError("timed out")

    cases: tuple[tuple[str, Any, str], ...] = (
        ("x" * 100, cut, "prompt_too_long"),
        (secret_prompt, cut, "answer_cut_off"),
        (secret_prompt, empty, "empty_answer"),
        (secret_prompt, missing, "model_not_found"),
        (secret_prompt, down, "ollama_unreachable"),
        (secret_prompt, timed_out, "timeout"),
    )
    for prompt, sender, expected in cases:
        with pytest.raises(ollama_local.OllamaError) as exc_info:
            ollama_local.complete(prompt, max_prompt_chars=50, send=sender)
        assert exc_info.value.reason == expected
        assert secret_prompt not in str(exc_info.value)
