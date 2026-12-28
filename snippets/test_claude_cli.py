from __future__ import annotations

from types import SimpleNamespace
from pathlib import Path
import subprocess
import sys
import time

import claude_cli
import pytest


@pytest.fixture
def configured_cli(monkeypatch):
    monkeypatch.setattr(claude_cli, "_verify_setup_once", lambda: None)
    monkeypatch.setattr(claude_cli, "_claude_cli_path", "/synthetic/claude")


@pytest.mark.parametrize("tools", [None, ["WebSearch", "WebFetch"]])
def test_membership_call_exposes_only_explicit_web_tools(configured_cli, monkeypatch, tools):
    calls = []

    def run(argv, **kwargs):
        work = Path(kwargs["cwd"])
        assert work.is_dir() and not list(work.iterdir())
        calls.append((argv, work))
        return SimpleNamespace(stdout="answer", returncode=0)

    monkeypatch.setattr(claude_cli.subprocess, "run", run)
    assert claude_cli.call_claude("prompt", allowed_tools=tools) == "answer"
    argv, work = calls[0]
    for flag in ("--safe-mode", "--restricted", "--strict-mcp-config", "--no-session-persistence", "--disable-slash-commands"):
        assert flag in argv
    assert argv[argv.index("--tools") + 1] == ",".join(tools or [])
    assert argv[argv.index("--disallowedTools") + 1] == "mcp__*"
    assert not work.exists()


def test_membership_call_rejects_non_web_tool_before_dispatch(monkeypatch):
    monkeypatch.setattr(claude_cli, "_verify_setup_once", lambda: pytest.fail("must validate first"))
    with pytest.raises(ValueError, match="WebSearch|WebFetch"):
        claude_cli.call_claude("prompt", allowed_tools=["Read"])


def test_metered_credentials_are_rechecked_after_setup(monkeypatch):
    monkeypatch.setattr(claude_cli, "_setup_verified", True)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "synthetic-marker")
    with pytest.raises(RuntimeError):
        claude_cli._verify_setup_once()


def test_silent_stream_has_wall_clock_deadline_and_reaps_process(configured_cli, monkeypatch):
    real_popen = subprocess.Popen
    processes = []

    def fake_cli(argv, **kwargs):
        assert "--tools" in argv
        process = real_popen([sys.executable, "-c", "import time; time.sleep(30)"], **kwargs)
        processes.append((process, Path(kwargs["cwd"])))
        return process

    monkeypatch.setattr(claude_cli.subprocess, "Popen", fake_cli)
    started = time.monotonic()
    with pytest.raises(subprocess.TimeoutExpired):
        list(claude_cli.call_claude_stream("prompt", timeout_seconds=0.15))
    assert time.monotonic() - started < 5
    assert processes[0][0].poll() is not None
    assert not processes[0][1].exists()


def test_default_membership_model_is_current_workhorse() -> None:
    assert claude_cli.DEFAULT_MODEL == "claude-sonnet-5-6"


def test_membership_call_strips_drop_env_and_base_url_from_child(configured_cli, monkeypatch) -> None:
    captured_env: dict[str, str] = {}
    for var in claude_cli.DROP_ENV:
        monkeypatch.setenv(var, f"synthetic-{var}")
    monkeypatch.setenv("KEEP_HARMLESS_VAR", "ok")

    def run(argv, **kwargs):
        del argv
        captured_env.update(kwargs["env"])
        return SimpleNamespace(stdout="answer", returncode=0)

    monkeypatch.setattr(claude_cli.subprocess, "run", run)
    assert claude_cli.call_claude("prompt") == "answer"
    for var in claude_cli.DROP_ENV:
        assert var not in captured_env
    assert captured_env.get("KEEP_HARMLESS_VAR") == "ok"


def test_drop_env_matches_the_fleetllm_package(monkeypatch) -> None:
    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[1] / "packages" / "fleetllm" / "src")
    )
    from fleetllm import core as fleetllm_core

    assert set(claude_cli.DROP_ENV) == set(fleetllm_core.DROP_ENV)
    assert len(claude_cli.DROP_ENV) == len(set(claude_cli.DROP_ENV))


def test_clean_env_strips_unlisted_credential_shaped_names(monkeypatch) -> None:
    dropped = ("NEWVENDOR_API_KEY", "NEWVENDOR_SECRET", "NEWVENDOR_SECRET_KEY", "newvendor_auth_token")
    kept = ("NEWVENDOR_API_KEY_PATH", "KEEP_HARMLESS_VAR")
    for var in (*dropped, *kept):
        monkeypatch.setenv(var, "synthetic")
    env = claude_cli._clean_env()
    assert not {name.upper() for name in dropped} & {name.upper() for name in env}
    assert set(kept) <= set(env)


@pytest.mark.parametrize("effort", [None, "low", "medium", "high", "xhigh", "max"])
def test_effort_is_passed_only_when_requested(configured_cli, monkeypatch, effort) -> None:
    calls = []

    def run(argv, **_kwargs):
        calls.append(argv)
        return SimpleNamespace(stdout="answer", returncode=0)

    monkeypatch.setattr(claude_cli.subprocess, "run", run)
    assert claude_cli.call_claude("prompt", effort=effort) == "answer"
    if effort is None:
        assert "--effort" not in calls[0]
    else:
        assert calls[0][calls[0].index("--effort") + 1] == effort


def test_stream_passes_effort_to_the_cli(configured_cli, monkeypatch) -> None:
    calls = []

    def fake_stream(argv, *_args):
        calls.append(argv)
        yield "ok"

    monkeypatch.setattr(claude_cli, "_stream_in_directory", fake_stream)
    assert list(claude_cli.call_claude_stream("prompt", effort="high")) == ["ok"]
    assert calls[0][calls[0].index("--effort") + 1] == "high"


def test_unknown_effort_is_rejected_before_dispatch(monkeypatch) -> None:
    monkeypatch.setattr(claude_cli, "_verify_setup_once", lambda: pytest.fail("must validate first"))
    with pytest.raises(ValueError, match="effort"):
        claude_cli.call_claude("prompt", effort="extreme")
    with pytest.raises(ValueError, match="effort"):
        list(claude_cli.call_claude_stream("prompt", effort="extreme"))


def test_membership_stream_strips_drop_env_from_child(configured_cli, monkeypatch) -> None:
    seen_env: dict[str, str] = {}
    for var in ("ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX"):
        monkeypatch.setenv(var, f"synthetic-{var}")
    real_popen = subprocess.Popen
    event = '{"type":"stream_event","event":{"type":"content_block_delta","delta":{"type":"text_delta","text":"ok"}}}'

    def fake_cli(argv, **kwargs):
        del argv
        seen_env.update(kwargs["env"])
        program = f"import sys; sys.stdin.read(); print({event!r}, flush=True)"
        return real_popen([sys.executable, "-c", program], **kwargs)

    monkeypatch.setattr(claude_cli.subprocess, "Popen", fake_cli)
    assert list(claude_cli.call_claude_stream("prompt", timeout_seconds=5)) == ["ok"]
    for var in ("ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX"):
        assert var not in seen_env


def test_empty_output_raises_safe_execution_error(monkeypatch) -> None:
    marker = "do-not-expose-this-token"
    monkeypatch.setattr(claude_cli, "_verify_setup_once", lambda: None)
    monkeypatch.setattr(claude_cli, "_claude_cli_path", "/synthetic/claude")
    monkeypatch.setattr(
        claude_cli.subprocess,
        "run",
        lambda *_args, **_kwargs: SimpleNamespace(stdout="", stderr=marker, returncode=0),
    )

    with pytest.raises(claude_cli.ClaudeExecutionError) as exc_info:
        claude_cli.call_claude("prompt")

    assert marker not in str(exc_info.value)


def test_stream_success_and_consumer_close_reap_owned_process(configured_cli, monkeypatch):
    real_popen = subprocess.Popen
    processes = []
    event = '{"type":"stream_event","event":{"type":"content_block_delta","delta":{"type":"text_delta","text":"answer"}}}'

    def fake_cli(argv, **kwargs):
        program = f"import sys,time; sys.stdin.read(); print({event!r},flush=True); time.sleep(30)"
        process = real_popen([sys.executable, "-c", program], **kwargs)
        processes.append(process)
        return process

    monkeypatch.setattr(claude_cli.subprocess, "Popen", fake_cli)
    stream = claude_cli.call_claude_stream("prompt", timeout_seconds=5)
    assert next(stream) == "answer"
    stream.close()
    assert processes[0].poll() is not None


def test_failed_membership_call_does_not_retain_sensitive_exception_context(configured_cli, monkeypatch):
    marker = "synthetic-private-content"
    monkeypatch.setattr(claude_cli.subprocess, "run", lambda *a, **k: SimpleNamespace(stdout=marker, stderr=marker, returncode=1))
    with pytest.raises(claude_cli.ClaudeExecutionError) as error:
        claude_cli.call_claude("prompt")
    assert marker not in str(error.value)
    assert error.value.__context__ is None
