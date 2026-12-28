"""Comprehensive unit and architectural-guard tests for ``fleetllm``."""

from __future__ import annotations

import ast
import json
import os
import stat
import subprocess
import sys
import time
import tomllib
from pathlib import Path
from typing import Any

import pytest

import fleetllm
from fleetllm import (
    DROP_ENV,
    AdvisoryJudgeRoute,
    Completion,
    LLMError,
    PolicyError,
    Reason,
    agy_cli,
    child_env,
    claude_cli,
    extract_json,
    is_subscription_fallback_disabled,
    load_judge_route,
    load_policy,
    resolve_effort,
    sha256_text,
    strip_fence,
    subscription_route,
    validated,
)
from fleetllm.core import classify_reason, run_cli
from fleetllm.evals import (
    extreme_flip_count,
    icc_one_way,
    ordinal_krippendorff_alpha,
    pairwise_agreement,
    parse_rubric,
    parse_winner,
    reason_overlap,
    run_dual_order,
    score_reply,
    valid_mark,
    wilson_lower_bound,
    within_group_sd,
)

PKG_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PKG_ROOT / "src" / "fleetllm"
REPO_ROOT = PKG_ROOT.parents[1]


def _which_fn(resolved: Path | None) -> object:
    def _which(_name: str) -> str | None:
        return str(resolved) if resolved is not None else None

    return _which


def _make_fake_cli(tmp_path: Path, name: str, script_body: str) -> Path:
    """Create a cross-platform fake CLI executable (POSIX shell or Windows .cmd)."""
    py_script = tmp_path / f"_{name}_impl.py"
    py_script.write_text(script_body, encoding="utf-8")
    if os.name == "nt":
        wrapper = tmp_path / f"{name}.cmd"
        cmd = f'@echo off\r\n"{sys.executable}" "{py_script}" %*\r\n'
        wrapper.write_text(cmd, encoding="utf-8")
        return wrapper
    wrapper = tmp_path / name
    wrapper.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{py_script}" "$@"\n', encoding="utf-8")
    wrapper.chmod(wrapper.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return wrapper


# ---------------------------------------------------------------------------
# Architectural & scope guards (enforced in CI)
# ---------------------------------------------------------------------------


def test_architectural_scope_cap_modules_and_loc() -> None:
    py_files = sorted(SRC_ROOT.rglob("*.py"))
    substantive = [p for p in py_files if p.name != "__init__.py"]
    assert len(substantive) <= 8, f"Expected <=8 substantive modules, found {len(substantive)}"
    code_loc = sum(
        1
        for p in py_files
        for line in p.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    )
    assert code_loc <= 1000, f"Expected <=1000 non-test LOC, found {code_loc}"


def test_stdlib_only_and_no_http_clients() -> None:
    forbidden_http = {"urllib", "http", "requests", "httpx", "aiohttp", "google", "anthropic"}
    for path in SRC_ROOT.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            roots: list[str] = []
            if isinstance(node, ast.Import):
                roots = [alias.name.split(".")[0] for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                roots = [node.module.split(".")[0]]
            for root in roots:
                assert root not in forbidden_http, f"Forbidden HTTP/SDK import {root!r} in {path}"
                assert root in sys.stdlib_module_names or root in {"fleetllm", "__future__"}, (
                    f"Non-stdlib import {root!r} in {path}"
                )


def test_evals_never_imports_transports() -> None:
    for path in (SRC_ROOT / "evals").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or "", *(alias.name for alias in node.names)]
            for name in names:
                assert "claude_cli" not in name and "agy_cli" not in name


def test_version_matches_pyproject() -> None:
    pyproject = tomllib.loads((PKG_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["version"] == fleetllm.__version__


# ---------------------------------------------------------------------------
# Core & environment isolation
# ---------------------------------------------------------------------------


def test_child_env_strips_drop_env_and_preserves_os_vars() -> None:
    source = {var: f"secret-{var}" for var in DROP_ENV}
    source["PATH"] = "/usr/bin"
    source["SYSTEMROOT"] = "C:\\Windows"
    source["APPDATA"] = "C:\\ProgramData\\demo\\Roaming"
    cleaned = child_env(source)
    for var in DROP_ENV:
        assert var not in cleaned
    assert cleaned["PATH"] == "/usr/bin"
    assert cleaned["SYSTEMROOT"] == "C:\\Windows"
    assert cleaned["APPDATA"] == "C:\\ProgramData\\demo\\Roaming"


def test_child_env_strips_credential_suffixes_case_insensitively() -> None:
    dropped = ["NEWVENDOR_API_KEY", "newvendor_api_key", "App_Secret", "X_SECRET_KEY"]
    dropped += ["X_AUTH_TOKEN", "gh_token", "Anthropic_Model"]
    kept = ["CLAUDE_CODE_OAUTH_TOKEN", "SSH_AUTH_SOCK", "SECRETARY", "HOME"]
    assert child_env(dict.fromkeys([*dropped, *kept], "x")) == dict.fromkeys(kept, "x")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("HTTP 429 Too Many Requests", Reason.QUOTA),
        ("Please sign in to continue", Reason.AUTH),
        ("processed 14290 rows", Reason.EXIT_ERROR),
        ("error in design in module", Reason.EXIT_ERROR),
    ],
)
def test_classify_reason_uses_word_boundaries(text: str, expected: Reason) -> None:
    assert classify_reason(text, Reason.EXIT_ERROR) is expected


def test_run_cli_without_stdin_text_does_not_inherit_parent_stdin() -> None:
    inner = "import sys; print('child:' + sys.stdin.read())"
    outer = (
        "import sys\n"
        "from fleetllm.core import run_cli\n"
        f"argv = [sys.executable, '-c', {inner!r}]\n"
        "proc, _ = run_cli(argv, model='m', transport='t', timeout_s=30)\n"
        "print(proc.stdout.strip())\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", outer],
        input="PARENT",
        capture_output=True,
        text=True,
        env={**os.environ, "PYTHONPATH": str(SRC_ROOT.parent)},
        check=True,
    )
    assert done.stdout.strip() == "child:"


def _pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def test_run_cli_timeout_kills_process_tree(tmp_path: Path) -> None:
    # The grandchild inherits the output pipes, so an incomplete kill also blocks the caller.
    pid_file = tmp_path / "grandchild.pid"
    script = (
        "import pathlib, subprocess, sys, time\n"
        "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
        f"pathlib.Path({str(pid_file)!r}).write_text(str(child.pid))\n"
        "time.sleep(60)\n"
    )
    started = time.monotonic()
    with pytest.raises(LLMError) as exc_info:
        run_cli([sys.executable, "-c", script], model="m", transport="t", timeout_s=3)
    assert exc_info.value.reason is Reason.TIMEOUT
    assert exc_info.value.elapsed_ms >= 3000
    assert time.monotonic() - started < 30
    if os.name == "posix":
        grandchild = int(pid_file.read_text())
        deadline = time.monotonic() + 10
        while _pid_alive(grandchild) and time.monotonic() < deadline:
            time.sleep(0.05)
        assert not _pid_alive(grandchild)


# ---------------------------------------------------------------------------
# Subscription claude_cli transport
# ---------------------------------------------------------------------------


def test_claude_cli_complete_parses_envelope_and_strips_drop_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    record_file = tmp_path / "claude_seen.json"
    fake = _make_fake_cli(
        tmp_path,
        "claude",
        f"""
import json, os, sys
prompt = sys.stdin.buffer.read().decode("utf-8")
Path = __import__("pathlib").Path
Path({str(record_file)!r}).write_text(json.dumps({{
    "argv": sys.argv[1:],
    "cwd_files": os.listdir(os.getcwd()),
    "prompt": prompt,
    "leaked": [k for k in {list(DROP_ENV)!r} if k in os.environ],
}}), encoding="utf-8")
print(json.dumps({{
    "type": "result",
    "is_error": False,
    "result": "  Hello from Claude  ",
    "total_cost_usd": 0.042,
    "usage": {{"input_tokens": 120, "cache_read_input_tokens": 30, "output_tokens": 45}},
}}))
""",
    )
    for var in DROP_ENV:
        monkeypatch.setenv(var, f"leak-{var}")
    monkeypatch.setattr(claude_cli.shutil, "which", _which_fn(fake))

    comp = claude_cli.complete("Say hi — 2−1", model="claude-sonnet-5-6", effort="high")
    assert comp.text == "Hello from Claude"
    assert comp.model == "claude-sonnet-5-6"
    assert comp.transport == "subscription_cli"
    assert comp.input_tokens == 120
    assert comp.cached_input_tokens == 30
    assert comp.output_tokens == 45
    assert comp.cost_usd == pytest.approx(0.042)
    assert comp.prompt_sha256 == sha256_text("Say hi — 2−1")
    assert comp.response_sha256 == sha256_text("Hello from Claude")

    seen: dict[str, Any] = json.loads(record_file.read_text(encoding="utf-8"))
    assert seen["leaked"] == []
    assert seen["cwd_files"] == []
    assert "--output-format" in seen["argv"] and "json" in seen["argv"]
    assert "--safe-mode" in seen["argv"]
    assert seen["prompt"] == "Say hi — 2−1"
    assert "Say hi — 2−1" not in seen["argv"]
    assert seen["argv"][seen["argv"].index("--effort") + 1] == "high"


def test_claude_cli_counts_cache_creation_and_reports_served_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    envelope = {
        "result": "ok",
        "model": "claude-served",
        "usage": {"input_tokens": 10, "cache_creation_input_tokens": 90},
    }
    fake = _make_fake_cli(tmp_path, "claude", f"print({json.dumps(envelope)!r})")
    monkeypatch.setattr(claude_cli.shutil, "which", _which_fn(fake))
    comp = claude_cli.complete("hi", model="claude-requested")
    assert comp.input_tokens == 100
    assert comp.model == "claude-served"


@pytest.mark.parametrize(
    ("returncode", "stdout", "stderr", "expected_reason"),
    [
        (1, '{"is_error": true, "result": "5-hour limit will reset soon"}', "", Reason.QUOTA),
        (1, "", "OAuth token has expired, run /login", Reason.AUTH),
        (0, "not-json-at-all", "", Reason.BAD_OUTPUT),
        (0, '{"is_error": false, "result": "   "}', "", Reason.EMPTY_ANSWER),
        (
            1,
            '{"is_error": true, "result": "SECRET_PROMPT_LEAK"}',
            "SECRET_STDERR",
            Reason.EXIT_ERROR,
        ),
    ],
)
def test_claude_cli_error_reasons_and_redaction(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    returncode: int,
    stdout: str,
    stderr: str,
    expected_reason: Reason,
) -> None:
    body = (
        f"import sys\nsys.stdout.write({stdout!r})\n"
        f"sys.stderr.write({stderr!r})\nsys.exit({returncode})\n"
    )
    fake = _make_fake_cli(tmp_path, "claude", body)
    monkeypatch.setattr(claude_cli.shutil, "which", _which_fn(fake))
    with pytest.raises(LLMError) as exc_info:
        claude_cli.complete("prompt", model="claude-opus-5-6")
    assert exc_info.value.reason is expected_reason
    assert "SECRET_PROMPT_LEAK" not in str(exc_info.value)
    assert "SECRET_STDERR" not in str(exc_info.value)


def test_claude_cli_validation_and_missing_cli(monkeypatch: pytest.MonkeyPatch) -> None:
    for bad_model in ("   ", "--dangerously-skip-permissions"):
        with pytest.raises(ValueError, match="model"):
            claude_cli.complete("hi", model=bad_model)
    with pytest.raises(ValueError, match="effort"):
        claude_cli.complete("hi", model="claude-sonnet-5-6", effort="none")
    with pytest.raises(ValueError, match="WebSearch"):
        claude_cli.complete("hi", model="claude-sonnet-5-6", allowed_tools=["Read"])

    monkeypatch.setattr(claude_cli.shutil, "which", _which_fn(None))
    assert claude_cli.signed_in() is False
    with pytest.raises(LLMError) as exc_info:
        claude_cli.complete("hi", model="claude-sonnet-5-6")
    assert exc_info.value.reason is Reason.NO_CLI


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        ({"loggedIn": True, "authMethod": "claude.ai"}, True),
        ({"loggedIn": True, "authMethod": "other", "subscriptionType": "max"}, True),
        ({"loggedIn": True}, False),
        ({"loggedIn": True, "authMethod": "api_key", "subscriptionType": None}, False),
        ({"loggedIn": True, "authMethod": "api_key", "subscriptionType": " "}, False),
        ({"loggedIn": False, "authMethod": "claude.ai", "subscriptionType": "max"}, False),
        (["loggedIn"], False),
    ],
)
def test_claude_cli_signed_in_requires_subscription_login(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, status: object, expected: bool
) -> None:
    script = f"import os\nassert os.listdir() == []\nprint({json.dumps(status)!r})\n"
    fake = _make_fake_cli(tmp_path, "claude", script)
    monkeypatch.setattr(claude_cli.shutil, "which", _which_fn(fake))
    assert claude_cli.signed_in() is expected


# ---------------------------------------------------------------------------
# Subscription agy_cli transport
# ---------------------------------------------------------------------------


def test_agy_cli_complete_parses_envelope_and_strips_drop_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    record_file = tmp_path / "agy_seen.json"
    fake = _make_fake_cli(
        tmp_path,
        "agy",
        f"""
import json, os, sys
Path = __import__("pathlib").Path
Path({str(record_file)!r}).write_text(json.dumps({{
    "argv": sys.argv[1:],
    "prompt": sys.stdin.buffer.read().decode("utf-8"),
    "leaked": [k for k in {list(DROP_ENV)!r} if k in os.environ],
}}), encoding="utf-8")
print(json.dumps({{
    "status": "SUCCESS",
    "response": "  Gemini answer  ",
    "usage": {{
        "input_tokens": 500, "cache_read_tokens": 100, "output_tokens": 80, "thinking_tokens": 200
    }},
}}))
""",
    )
    for var in DROP_ENV:
        monkeypatch.setenv(var, f"leak-{var}")
    monkeypatch.setattr(agy_cli.shutil, "which", _which_fn(fake))

    monkeypatch.chdir(tmp_path)

    comp = agy_cli.complete(
        "Analyze — 2−1", model="gemini-4-neon-high", add_dirs=[".", tmp_path], effort="none"
    )
    assert comp.text == "Gemini answer"
    assert comp.transport == "subscription_agy"
    assert comp.input_tokens == 500
    assert comp.cached_input_tokens == 100
    assert comp.output_tokens == 80
    assert comp.reasoning_output_tokens == 200
    assert comp.cost_usd is None

    seen: dict[str, Any] = json.loads(record_file.read_text(encoding="utf-8"))
    argv: list[str] = seen["argv"]
    assert seen["leaked"] == []
    assert seen["prompt"] == "Analyze — 2−1"
    assert "-p" not in argv and "Analyze — 2−1" not in argv
    assert "--no-server" in argv and "--sandbox" in argv
    assert argv[argv.index("--effort") + 1] == "none"
    assert argv.count("--add-dir") == 1
    assert argv[argv.index("--add-dir") + 1] == str(tmp_path.resolve())


def test_agy_cli_rejects_option_like_and_unknown_arguments() -> None:
    with pytest.raises(ValueError, match="model"):
        agy_cli.complete("hi", model="--yolo")
    with pytest.raises(ValueError, match="effort"):
        agy_cli.complete("hi", model="gemini-4-neon-high", effort="extreme")
    with pytest.raises(ValueError, match="add_dirs"):
        agy_cli.complete("hi", model="gemini-4-neon-high", add_dirs=["--yolo"])


def test_agy_cli_errors(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_quota = _make_fake_cli(
        tmp_path, "agy", 'import sys; sys.stderr.write("Quota exhausted 429"); sys.exit(1)'
    )
    monkeypatch.setattr(agy_cli.shutil, "which", _which_fn(fake_quota))
    with pytest.raises(LLMError) as exc_info:
        agy_cli.complete("hi", model="gemini-4-neon-high")
    assert exc_info.value.reason is Reason.QUOTA

    fake_bad = _make_fake_cli(tmp_path, "agy", 'print(\'{"status": "FAILED", "response": ""}\')')
    monkeypatch.setattr(agy_cli.shutil, "which", _which_fn(fake_bad))
    with pytest.raises(LLMError) as exc_info2:
        agy_cli.complete("hi", model="gemini-4-neon-high")
    assert exc_info2.value.reason is Reason.BAD_OUTPUT


# ---------------------------------------------------------------------------
# Structured JSON repair
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("[1, 2]", "[1, 2]"),
        ("Result: [1, 2] as asked.", "[1, 2]"),
        ('See [1]: {"x": 2}', '{"x": 2}'),
        ('Per [1], {"x": 2}', '{"x": 2}'),
        ('See [notes]: {"x": 2}', '{"x": 2}'),
        ('Using {braces}: {"x": 2} and {more}', '{"x": 2}'),
        ('Rows: [{"x": 1}, {"x": 2}] end', '[{"x": 1}, {"x": 2}]'),
    ],
)
def test_extract_json_skips_bracketed_prose(text: str, expected: str) -> None:
    assert extract_json(text) == expected


@pytest.mark.parametrize("text", ['{"a": {"b": 1}, "c": ', '[{"a": 1}, {"b": '])
def test_extract_json_never_salvages_fragments_of_a_truncated_reply(text: str) -> None:
    with pytest.raises(ValueError, match="invalid JSON"):
        extract_json(text)


def test_structured_extract_and_one_turn_repair() -> None:
    assert strip_fence('```json\n{"a": 1}\n```') == '{"a": 1}'
    assert extract_json('Sure:\n```json\n{"x": 2}\n```\nDone.') == '{"x": 2}'
    with pytest.raises(ValueError, match="no JSON"):
        extract_json("plain prose only")

    replies = iter(['{"count": "bad"}', '{"count": 7}'])
    prompts: list[str] = []

    def fake_call(prompt: str) -> Completion:
        prompts.append(prompt)
        return Completion(text=next(replies), model="m", transport="t")

    def parse_count(raw: str) -> int:
        obj = json.loads(raw)
        if not isinstance(obj.get("count"), int):
            raise ValueError("count must be int")
        return int(obj["count"])

    value, completions = validated(fake_call, "give count", parse_count)
    assert value == 7
    assert len(completions) == 2
    assert "count must be int" in prompts[1]
    assert '{"count": "bad"}' in prompts[1]

    long_replies = iter(["x" * 5000, '{"count": 7}'])
    prompts.clear()

    def long_call(prompt: str) -> Completion:
        prompts.append(prompt)
        return Completion(text=next(long_replies), model="m", transport="t")

    validated(long_call, "give", parse_count)
    assert "x" * 2000 in prompts[1] and "x" * 2001 not in prompts[1]


# ---------------------------------------------------------------------------
# Policy loader
# ---------------------------------------------------------------------------


def test_policy_loads_real_config_and_fails_loudly_when_missing(tmp_path: Path) -> None:
    policy = load_policy(REPO_ROOT / "config" / "llm_routing_policy.json")
    assert policy.preferred_provider_order == ("gemini", "claude")
    assert "claude" in policy.allowed_subscription_backends
    judge = load_judge_route(REPO_ROOT / "config" / "judge_route.json", policy=policy)
    assert judge.backend == "claude"
    assert judge.model == "claude-opus-5-6"

    with pytest.raises(PolicyError):
        load_policy(tmp_path / "missing.json")
    bad = tmp_path / "bad.json"
    bad.write_text('{"$schema": "wrong"}', encoding="utf-8")
    with pytest.raises(PolicyError):
        load_judge_route(bad)
    bad.write_bytes(b"\xff\xfe{}")
    with pytest.raises(PolicyError):
        load_policy(bad)


def _config_variant(tmp_path: Path, name: str, *, drop: str = "", **overrides: object) -> Path:
    raw: dict[str, Any] = json.loads((REPO_ROOT / "config" / name).read_text(encoding="utf-8"))
    raw.update(overrides)
    raw.pop(drop, None)
    target = tmp_path / name
    target.write_text(json.dumps(raw), encoding="utf-8")
    return target


def test_policy_disabled_backends_fail_closed(tmp_path: Path) -> None:
    name = "llm_routing_policy.json"
    with pytest.raises(PolicyError, match="disabled_backends"):
        load_policy(_config_variant(tmp_path, name, drop="disabled_backends"))
    with pytest.raises(PolicyError, match="disabled backends"):
        load_policy(_config_variant(tmp_path, name, disabled_backends=["claude"]))


def test_policy_rejects_missing_or_blank_required_entries(tmp_path: Path) -> None:
    name = "llm_routing_policy.json"
    for section in ("role_defaults", "canonical_environment"):
        with pytest.raises(PolicyError, match=f"{section} must be an object"):
            load_policy(_config_variant(tmp_path, name, drop=section))
    with pytest.raises(PolicyError, match=r"role_defaults\.driver"):
        load_policy(_config_variant(tmp_path, name, role_defaults={"driver": " "}))
    blank_env = {"instructions_home": " "}
    with pytest.raises(PolicyError, match=r"canonical_environment\.instructions_home"):
        load_policy(_config_variant(tmp_path, name, canonical_environment=blank_env))


def test_resolve_effort_prefers_override_then_policy_default(tmp_path: Path) -> None:
    policy = load_policy(REPO_ROOT / "config" / "llm_routing_policy.json")
    assert dict(policy.model_effort_defaults)["gemini-4-neon"] == "high"
    assert resolve_effort("gemini-4-neon", policy=policy) == "high"
    assert resolve_effort("gemini-4-neon", effort=" low ", policy=policy) == "low"
    assert resolve_effort("unlisted-model", policy=policy) is None
    assert resolve_effort("unlisted-model", effort="none", policy=policy) == "none"
    assert resolve_effort("gemini-4-neon") is None
    for bad_effort in ("extreme", ""):
        with pytest.raises(ValueError, match="effort"):
            resolve_effort("gemini-4-neon", effort=bad_effort, policy=policy)

    # Snapshots committed before the field existed still load.
    name = "llm_routing_policy.json"
    older = load_policy(_config_variant(tmp_path, name, drop="model_effort_defaults"))
    assert older.model_effort_defaults == ()


@pytest.mark.parametrize(
    "defaults", [None, ["high"], {"": "high"}, {"m": "extreme"}, {"m": None}, {"m": ["high"]}]
)
def test_policy_rejects_invalid_model_effort_defaults(tmp_path: Path, defaults: object) -> None:
    path = _config_variant(tmp_path, "llm_routing_policy.json", model_effort_defaults=defaults)
    with pytest.raises(PolicyError, match="model_effort_defaults"):
        load_policy(path)


def test_subscription_route_applies_overrides_and_fails_closed(tmp_path: Path) -> None:
    backends = ["claude", "gemini"]
    policy = load_policy(
        _config_variant(
            tmp_path,
            "llm_routing_policy.json",
            allowed_subscription_backends=[*backends, "codex"],
            default_application_route=backends,
        )
    )
    primary, disabled = policy.primary_backend_env, policy.fallback_disabled_env
    assert subscription_route(policy, environ={}) == ("claude", "gemini")
    assert subscription_route(policy, environ={primary: " Gemini "}) == ("gemini", "claude")
    assert subscription_route(policy, environ={primary: "gemini", disabled: "on"}) == ("gemini",)
    for bad_primary in ("codex", "unknown", ""):
        with pytest.raises(PolicyError, match=primary):
            subscription_route(policy, environ={primary: bad_primary})

    for value in ("", "0", "false", "No", "off"):
        assert is_subscription_fallback_disabled({disabled: value}, policy=policy) is False
    for value in ("1", "TRUE", "yes", " on "):
        assert is_subscription_fallback_disabled({disabled: value}, policy=policy) is True
    with pytest.raises(PolicyError, match=disabled):
        is_subscription_fallback_disabled({disabled: "maybe"}, policy=policy)
    with pytest.raises(PolicyError, match=disabled):
        subscription_route(policy, environ={disabled: "2"})


def test_judge_route_qualification_and_disabled_backend(tmp_path: Path) -> None:
    default = AdvisoryJudgeRoute("claude", "claude-opus-5-6", "high")
    assert default.status == "advisory_only" and default.qualification_receipt is None

    name = "judge_route.json"
    for receipt in ({"run": "r1"}, "receipt-r1"):
        path = _config_variant(tmp_path, name, status="qualified", qualification_receipt=receipt)
        judge = load_judge_route(path)
        assert judge.status == "qualified" and judge.qualification_receipt == receipt
    invalid: list[tuple[str, object]] = [
        ("qualified", None),
        ("qualified", {}),
        ("qualified", "  "),
        ("qualified", True),
        ("advisory_only", "receipt-r1"),
        ("draft", None),
    ]
    for status, receipt in invalid:
        with pytest.raises(PolicyError):
            load_judge_route(
                _config_variant(tmp_path, name, status=status, qualification_receipt=receipt)
            )

    policy = load_policy(
        _config_variant(
            tmp_path,
            "llm_routing_policy.json",
            allowed_subscription_backends=["claude", "codex"],
        )
    )
    with pytest.raises(PolicyError, match="codex"):
        load_judge_route(_config_variant(tmp_path, name, backend="codex"), policy=policy)


# ---------------------------------------------------------------------------
# Pure evals: rubric, pairwise, stats
# ---------------------------------------------------------------------------


def test_rubric_parse_and_gate_capped_scoring(tmp_path: Path) -> None:
    (tmp_path / "_shared.md").write_text("Shared def.\n", encoding="utf-8")
    rubric_path = tmp_path / "memo.md"
    rubric_path.write_text(
        "Include: _shared.md\nPass threshold: 0.75\n\n"
        "## Facet: depth [weight: 0.6]\n## Facet: clarity [weight: 0.4]\n"
        "## Gate: grounded [cap: 0.5]\n",
        encoding="utf-8",
    )
    spec = parse_rubric(rubric_path)
    assert "Shared def." in spec.text
    assert spec.threshold == 0.75
    assert spec.weights == {"depth": 0.6, "clarity": 0.4}
    assert spec.caps == {"grounded": 0.5}
    assert valid_mark(0.5) and not valid_mark(True) and not valid_mark(0.7)

    passing_reply = json.dumps(
        {
            "scores": {"depth": 1.0, "clarity": 0.5, "grounded": 1.0},
            "checks": {"c1": True},
            "rationale": "ok",
        }
    )
    passing = score_reply(passing_reply, spec, check_ids=["c1"])
    assert passing.status == "graded"
    assert passing.score == 0.8
    assert passing.passed is True
    assert passing.missed_checks == ()

    capped_reply = json.dumps(
        {
            "scores": {"depth": 1.0, "clarity": 1.0, "grounded": 0.5},
            "checks": {"c1": False},
            "rationale": "gap",
        }
    )
    capped = score_reply(capped_reply, spec, check_ids=["c1"])
    assert capped.status == "graded"
    assert capped.score == 0.5
    assert capped.passed is False
    assert capped.missed_checks == ("c1",)

    degraded = score_reply("not json", spec, check_ids=["c1"])
    assert degraded.status == "judge_degraded"
    assert degraded.score is None
    assert degraded.passed is False

    trailing = score_reply(f"{passing_reply}\nNote: {{see notes}}", spec, check_ids=["c1"])
    assert trailing.score == 0.8


def test_rubric_rejects_includes_outside_its_folder(tmp_path: Path) -> None:
    outside = tmp_path / "outside.md"
    outside.write_text("## Facet: leaked [weight: 1.0]\n", encoding="utf-8")
    folder = tmp_path / "rubrics"
    folder.mkdir()
    rubric_path = folder / "r.md"
    for include in ("../outside.md", str(outside)):
        rubric_path.write_text(f"Include: {include}\n", encoding="utf-8")
        with pytest.raises(ValueError, match="escapes"):
            parse_rubric(rubric_path)


def test_rubric_accepts_hyphens_and_rejects_unusable_definitions(tmp_path: Path) -> None:
    rubric_path = tmp_path / "r.md"
    rubric_path.write_text(
        "## Facet: deep-work [weight: 1.0]\n## Gate: no-leaks [cap: 0.0]\n", encoding="utf-8"
    )
    spec = parse_rubric(rubric_path)
    assert spec.weights == {"deep-work": 1.0} and spec.caps == {"no-leaks": 0.0}

    for body, message in (
        ("Just prose.\n", "no facets"),
        ("## Facet: a [weight: 0.5]\n## Facet: a [weight: 0.5]\n", "duplicate"),
        ("## Facet: a [weight: 1.0]\n## Gate: a [cap: 0.5]\n", "duplicate"),
        ("## Facet: a [weight: 1.0]\n## Gate: b\n", "malformed"),
        ("## Facet: a [weight: 0]\n", "positive"),
    ):
        rubric_path.write_text(body, encoding="utf-8")
        with pytest.raises(ValueError, match=message):
            parse_rubric(rubric_path)


def test_pairwise_dual_order_and_wilson_lower_bound() -> None:
    assert parse_winner('```json\n{"winner": "B"}\n```') == "B"
    assert parse_winner("garbage") is None
    assert parse_winner('{"winner": ["A"]}') is None
    assert parse_winner('{"winner": "A"} because {B} was weaker') == "A"

    # Consistent candidate winner: in AB candidate is B; in BA candidate is A.
    calls = iter(['{"winner": "B"}', '{"winner": "A"}'])
    outcome = run_dual_order(lambda _a, _b: next(calls), "inc", "cand")
    assert outcome.ab == "candidate"
    assert outcome.ba == "candidate"
    assert outcome.agreed is True
    assert outcome.judge_errors == 0

    # Position bias (always picks A): AB -> incumbent, BA -> candidate, agreed=False.
    biased = run_dual_order(lambda _a, _b: '{"winner": "A"}', "inc", "cand")
    assert biased.ab == "incumbent"
    assert biased.ba == "candidate"
    assert biased.agreed is False

    # Judge infra error becomes None + judge_errors=2.
    def failing_judge(_a: str, _b: str) -> str:
        raise LLMError(Reason.TIMEOUT, model="m", transport="t")

    err = run_dual_order(failing_judge, "inc", "cand")
    assert err.ab is None and err.ba is None and err.judge_errors == 2

    # Misconfiguration is not a judge error: it must fail loudly.
    def misconfigured_judge(_a: str, _b: str) -> str:
        raise ValueError("model must be explicitly specified")

    with pytest.raises(ValueError, match="model"):
        run_dual_order(misconfigured_judge, "inc", "cand")

    assert wilson_lower_bound(0, 0) == 0.0
    assert wilson_lower_bound(9, 9) == pytest.approx(0.700855, rel=1e-4)


def test_stability_stats() -> None:
    labels = [["pass", "pass", "pass"], ["go", "go", "pass"]]
    assert pairwise_agreement(labels) == pytest.approx(4 / 6)
    assert extreme_flip_count([["pass", "go"], ["pass", "watch"]], low={"pass"}, high={"go"}) == 1
    assert ordinal_krippendorff_alpha([[0, 0, 0], [0, 0, 0]]) == 0.0
    assert ordinal_krippendorff_alpha([[0, 0, 0], [3, 3, 3]]) == pytest.approx(1.0)
    # Hand-computed: Do = 18/8, De = 600/56, alpha = 1 - 126/600.
    assert ordinal_krippendorff_alpha([[0, 0], [0, 1], [1, 1], [2, 2]]) == pytest.approx(0.79)
    assert ordinal_krippendorff_alpha([[0], [1]]) is None
    assert within_group_sd([[50.0, 50.0], [60.0, 60.0]]) == 0.0
    assert icc_one_way([[10.0, 10.2, 9.8], [80.0, 80.1, 79.9]]) == pytest.approx(0.9999, abs=1e-3)
    same = ["strong margin growth"]
    assert reason_overlap([[same, same]]) == 1.0
    assert reason_overlap([[same, same, []]]) == pytest.approx(1 / 3)
    assert reason_overlap([[[], []]]) is None
