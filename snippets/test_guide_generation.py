"""Tests for the AGENTS_GUIDE.md self-update logic in sync_agent_stubs.py.

Structural assertions only — never the exact prose of a generated table, which changes as
skills/agents/projects come and go. We assert: the right sections exist, counts/names match the
live filesystem, marker injection preserves surrounding prose, and re-rendering is idempotent.

Run:  python -m pytest <local-project>/snippets/test_guide_generation.py
"""

from __future__ import annotations

import json
import os
import struct
import subprocess
import sys
import zlib
from datetime import date
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import sync_agent_stubs as s  # noqa: E402

def _body_without_link_targets(text: str) -> str:
    # Text and link labels stay source-owned; the independent graph test checks relocated targets.
    return s.MARKDOWN_LINK.sub(lambda match: match.group(1) + "TARGET" + match.group(3), text)


MARKER_KEYS = ("skills", "procedures")


def test_hook_probe_marks_project_as_safe_for_sandboxed_runtimes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / ".git").mkdir()
    calls: list[list[str]] = []

    def record_run(args: list[str], **_kwargs: object) -> SimpleNamespace:
        calls.append(args)
        return SimpleNamespace(stdout="")

    monkeypatch.setattr(s.subprocess, "run", record_run)

    s.ensure_hooks(tmp_path, dry=True)

    assert calls
    assert calls[0][1:3] == ["-c", f"safe.directory={tmp_path}"]


def test_instruction_paths_are_derived_instead_of_machine_bound() -> None:
    expected_root = Path(s.__file__).resolve().parents[1]

    assert s.ROOT_REPO == expected_root
    assert s.PROCEDURES_DIR == expected_root / "procedures"
    assert s.HOOKS_DIR == expected_root / "githooks"
    configured_root = os.environ.get("BHANU_DEVELOPER_ROOT")
    expected_project_root = (
        Path(configured_root).expanduser().resolve()
        if configured_root
        else expected_root.parent
    )
    assert s.PROJECT_ROOT == expected_project_root
    assert s.SCRATCH == expected_project_root


def test_global_runtime_rulebooks_are_generated_from_canonical_sources() -> None:
    artifacts = s.build_global_rulebook_artifacts()

    assert s.CODEX_GLOBAL_AGENTS in artifacts
    assert s.CLAUDE_GLOBAL_RULES in artifacts
    assert s.GEMINI_GLOBAL_RULES in artifacts
    local_agents = s.AGENTS_MD.read_text(encoding="utf-8")
    global_agents = s.relocate_markdown_links(
        s.GLOBAL_MD.read_text(encoding="utf-8"), s.ROOT_REPO
    )
    for artifact in artifacts.values():
        assert global_agents in artifact
        assert local_agents not in artifact
        assert "@AGENTS.md" not in artifact
        assert "@./AGENTS.md" not in artifact
    assert "Generated from" in artifacts[s.CLAUDE_GLOBAL_RULES]
    assert "Generated from" in artifacts[s.GEMINI_GLOBAL_RULES]
    assert str((s.PROCEDURES_DIR / "INDEX.md").resolve()) in artifacts[
        s.GEMINI_GLOBAL_RULES
    ]
    assert "manual fallback" not in artifacts[s.GEMINI_GLOBAL_RULES]
    assert s.detect_global_reference_drift(artifacts) == []


def test_mac_bootstrap_uses_the_clone_and_home_directories() -> None:
    bootstrap = (s.ROOT_REPO / "snippets" / "bootstrap_mac.sh").read_text(
        encoding="utf-8"
    )

    assert 'ROOT_REPO=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)' in bootstrap
    assert (
        'PROJECT_ROOT=${BHANU_DEVELOPER_ROOT:-"$(dirname "$ROOT_REPO")"}' in bootstrap
    )
    assert 'for PROJECT_DIR in "$PROJECT_ROOT"/*' in bootstrap
    assert "--check --artifacts-only" in bootstrap
    assert "BHANU_SCRATCH_ROOT" not in bootstrap
    assert "C:" + "/" + "Users/" not in bootstrap
    assert "C:" + "\\Users\\" not in bootstrap


def test_local_hook_directory_does_not_shadow_shared_safety_hooks(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / ".git").mkdir()
    (tmp_path / ".githooks").mkdir()
    calls: list[list[str]] = []

    def record_run(args: list[str], **_kwargs: object) -> SimpleNamespace:
        calls.append(args)
        return SimpleNamespace(stdout=".githooks")

    monkeypatch.setattr(s.subprocess, "run", record_run)
    actions = s.ensure_hooks(tmp_path, dry=True)

    assert actions == [f"set core.hooksPath -> {s.HOOKS_DIR.as_posix()}"]


def test_shared_hooks_expose_required_composed_capabilities() -> None:
    assert s.detect_hook_capability_drift() == []


def test_shared_hook_is_the_only_owner_of_global_instruction_gate() -> None:
    shared = (s.HOOKS_DIR / "pre-push").read_text(encoding="utf-8")
    assert (
        shared.splitlines().count(
            '  run "$python_bin" "$stubs" --check --artifacts-only'
        )
        == 1
    )
    earnings_hook = s.SCRATCH / "earnings-summary" / ".githooks" / "pre-push"
    if earnings_hook.exists():
        assert "sync_agent_stubs.py" not in earnings_hook.read_text(encoding="utf-8")


def test_shared_hooks_do_not_bypass_install_or_guess_project_validation() -> None:
    pre_commit = (s.HOOKS_DIR / "pre-commit").read_text(encoding="utf-8")
    pre_push = (s.HOOKS_DIR / "pre-push").read_text(encoding="utf-8")

    assert "no-verify" not in pre_commit
    assert "no-verify" not in pre_push
    for command in ("uv sync", "npm install", "ruff check", "pyright", "pytest -q"):
        assert command not in pre_push
    assert 'run sh "$local_hook" "$@"' in pre_push
    assert 'if [ "$root" = "$hook_repo" ]' in pre_push
    assert 'git rev-parse --git-common-dir' in pre_push
    assert 'run "$python_bin" "$public_boundary"' in pre_push
    assert 'run "$python_bin" "$stubs" --check --artifacts-only' in pre_push


def test_instruction_push_gate_runs_in_linked_worktree(tmp_path: Path) -> None:
    main_repo = tmp_path / "agent-instructions"
    main_repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=main_repo, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=main_repo, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=main_repo, check=True)
    (main_repo / "githooks").mkdir()
    (main_repo / "githooks" / "pre-push").write_text(
        (s.HOOKS_DIR / "pre-push").read_text(encoding="utf-8"), encoding="utf-8"
    )
    (main_repo / "snippets").mkdir()
    (main_repo / "snippets" / "sync_agent_stubs.py").write_text("# stub\n", encoding="utf-8")
    (main_repo / "snippets" / "check_public_boundary.py").write_text("# stub\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=main_repo, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=main_repo, check=True)

    worktree = tmp_path / "wt-feature"
    subprocess.run(
        ["git", "worktree", "add", "-q", "-b", "feature", str(worktree)],
        cwd=main_repo,
        check=True,
    )

    call_log = tmp_path / "wt-python-calls.log"
    fake_python = tmp_path / "wt-python"
    fake_python.write_text(
        "#!/bin/sh\n"
        'printf \'%s\\n\' "$*" >> "$PYTHON_LOG"\n',
        encoding="utf-8",
    )
    fake_python.chmod(0o755)
    env = {
        **os.environ,
        "PYTHON_BIN": str(fake_python),
        "PYTHON_LOG": str(call_log),
    }
    env.pop("AGENT_INSTRUCTIONS_HOME", None)

    completed = subprocess.run(
        ["sh", str(main_repo / "githooks" / "pre-push")],
        cwd=worktree,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
    calls = call_log.read_text(encoding="utf-8")
    expected_wt = worktree.resolve()
    assert f"{expected_wt / 'snippets' / 'check_public_boundary.py'}" in calls
    assert f"{expected_wt / 'snippets' / 'sync_agent_stubs.py'} --check --artifacts-only" in calls
    assert f"-m pytest {expected_wt / 'snippets'} -q" in calls
    assert f"-m pytest {expected_wt / 'packages' / 'fleetllm' / 'tests'} -q" in calls


def test_pre_commit_blocks_inline_secret_without_echoing_value(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=tmp_path, check=True)
    secret_value = "-".join(("highly", "sensitive", "test", "token"))
    source = tmp_path / "settings.py"
    assignment = "api" + "_key = " + repr(secret_value)
    source.write_text(f"{assignment}\n", encoding="utf-8")
    subprocess.run(["git", "add", "settings.py"], cwd=tmp_path, check=True)

    completed = subprocess.run(
        ["sh", str(s.HOOKS_DIR / "pre-commit")],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 1
    assert "settings.py" in completed.stderr
    assert secret_value not in completed.stderr


def test_pre_commit_allows_environment_variable_placeholder(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=tmp_path, check=True)
    source = tmp_path / "registry.json"
    source.write_text(
        '{"GITHUB_PERSONAL_ACCESS_TOKEN": "${GITHUB_PERSONAL_ACCESS_TOKEN}"}\n',
        encoding="utf-8",
    )
    subprocess.run(["git", "add", "registry.json"], cwd=tmp_path, check=True)

    completed = subprocess.run(
        ["sh", str(s.HOOKS_DIR / "pre-commit")],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr


def test_pre_commit_scans_staged_credential_renames(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=tmp_path, check=True)
    source = tmp_path / "settings.txt"
    source.write_text("safe fixture\n", encoding="utf-8")
    subprocess.run(["git", "add", "settings.txt"], cwd=tmp_path, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-qm",
            "fixture",
        ],
        cwd=tmp_path,
        check=True,
    )
    subprocess.run(
        ["git", "mv", "settings.txt", "token.json"], cwd=tmp_path, check=True
    )

    completed = subprocess.run(
        ["sh", str(s.HOOKS_DIR / "pre-commit")],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 1
    assert "token.json" in completed.stderr



def test_instruction_push_gate_fails_closed_and_runs_the_full_suite() -> None:
    pre_push = (s.HOOKS_DIR / "pre-push").read_text(encoding="utf-8")

    override = pre_push.index('if [ -n "${PYTHON_BIN:-}" ]')
    python3_fallback = pre_push.index("elif has python3; then")
    python_fallback = pre_push.index("elif has python; then")
    assert override < python3_fallback < python_fallback
    for failure in (
        "no Python interpreter",
        "PYTHON_BIN is not executable",
        "instruction sync entrypoint is missing",
        "pytest is unavailable",
    ):
        assert failure in pre_push
    assert 'run "$python_bin" -m pytest "$instructions_home/snippets" -q' in pre_push



def test_instruction_push_gate_honors_python_override(
    tmp_path: Path,
) -> None:
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    fake_git = fake_bin / "git"
    fake_git.write_text(
        '#!/bin/sh\nif [ "$2" = "--local-env-vars" ]; then\n'
        "  printf '%s\\n' GIT_DIR GIT_WORK_TREE GIT_CONFIG_PARAMETERS\n"
        "else\n  printf '%s\\n' \"$EXPECTED_ROOT\"\nfi\n",
        encoding="utf-8",
    )
    fake_git.chmod(0o755)
    call_log = tmp_path / "python-calls.log"
    fake_python = tmp_path / "chosen-python"
    fake_python.write_text(
        "#!/bin/sh\n"
        '[ -z "${GIT_DIR+x}${GIT_WORK_TREE+x}${GIT_CONFIG_PARAMETERS+x}" ] || exit 55\n'
        'printf \'%s\\n\' "$*" >> "$PYTHON_LOG"\n',
        encoding="utf-8",
    )
    fake_python.chmod(0o755)
    instruction_home = tmp_path / "instruction-home"
    (instruction_home / "snippets").mkdir(parents=True)
    (instruction_home / "snippets" / "sync_agent_stubs.py").write_text(
        "# test stub\n", encoding="utf-8"
    )
    (instruction_home / "snippets" / "check_public_boundary.py").write_text(
        "# test stub\n", encoding="utf-8"
    )
    env = {
        **os.environ,
        "PATH": os.pathsep.join((str(fake_bin), os.environ["PATH"])),
        "EXPECTED_ROOT": str(s.ROOT_REPO),
        "AGENT_INSTRUCTIONS_HOME": str(instruction_home),
        "PYTHON_BIN": str(fake_python),
        "PYTHON_LOG": str(call_log),
        "GIT_DIR": str(tmp_path / "other-repository"),
        "GIT_WORK_TREE": str(tmp_path / "other-worktree"),
        "GIT_CONFIG_PARAMETERS": "'core.bare=true'",
    }

    completed = subprocess.run(
        ["sh", str(s.HOOKS_DIR / "pre-push")],
        cwd=s.ROOT_REPO,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
    calls = call_log.read_text(encoding="utf-8")
    assert "-c import pytest" in calls
    assert "sync_agent_stubs.py --check --artifacts-only" in calls
    assert "-m pytest" in calls
    assert f"-m pytest {instruction_home / 'snippets'} -q" in calls


def test_instruction_push_gate_rejects_invalid_python_override(tmp_path: Path) -> None:
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    fake_git = fake_bin / "git"
    fake_git.write_text(
        '#!/bin/sh\nif [ "$2" = "--local-env-vars" ]; then\n'
        "  printf '%s\\n' GIT_DIR GIT_WORK_TREE GIT_CONFIG_PARAMETERS\n"
        "else\n  printf '%s\\n' \"$EXPECTED_ROOT\"\nfi\n",
        encoding="utf-8",
    )
    fake_git.chmod(0o755)
    env = {
        **os.environ,
        "PATH": os.pathsep.join((str(fake_bin), os.environ["PATH"])),
        "EXPECTED_ROOT": str(s.ROOT_REPO),
        "PYTHON_BIN": str(tmp_path / "missing-python"),
    }

    completed = subprocess.run(
        ["sh", str(s.HOOKS_DIR / "pre-push")],
        cwd=s.ROOT_REPO,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 1
    assert "PYTHON_BIN is not executable" in completed.stderr


def test_semantic_linter_rejects_reversed_canonical_direction(tmp_path: Path) -> None:
    bad = tmp_path / "bad.md"
    bad.write_text(
        "Claude skills are canonical and procedures are overwritten.\n",
        encoding="utf-8",
    )
    findings = s.detect_semantic_drift([bad])
    assert any("canonical direction" in finding for finding in findings)


def test_semantic_linter_rejects_stale_definitions_pointer(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    (project / "AGENTS.md").write_text("No `DEFINITIONS.md` yet.\n", encoding="utf-8")
    (project / "DEFINITIONS.md").write_text("# Definitions\n", encoding="utf-8")
    findings = s.detect_semantic_drift([project / "AGENTS.md"])
    assert any("claims no DEFINITIONS.md" in finding for finding in findings)


def test_semantic_linter_validates_explicit_root_heading_refs(tmp_path: Path) -> None:
    root = tmp_path / "AGENTS.md"
    child = tmp_path / "child.md"
    root.write_text("# Rules\n\n## Existing\n", encoding="utf-8")
    child.write_text("Apply [[root:Missing]].\n", encoding="utf-8")
    findings = s.detect_semantic_drift([child], root_doc=root)
    assert any("missing root heading" in finding for finding in findings)


def test_semantic_linter_rejects_ordinary_stale_heading_reference(
    tmp_path: Path,
) -> None:
    root = tmp_path / "AGENTS.md"
    child = tmp_path / "child.md"
    root.write_text("# Rules\n\n## Existing\n", encoding="utf-8")
    child.write_text("Use global `AGENTS.md` §Missing Heading.\n", encoding="utf-8")
    findings = s.detect_semantic_drift([child], root_doc=root)
    assert any("missing root heading" in finding for finding in findings)


def test_semantic_linter_rejects_missing_local_markdown_link(tmp_path: Path) -> None:
    doc = tmp_path / "doc.md"
    doc.write_text("Read [missing](missing.REFERENCE.md).\n", encoding="utf-8")
    findings = s.detect_semantic_drift([doc])
    assert any("missing Markdown target" in finding for finding in findings)


def test_semantic_linter_rejects_missing_backticked_procedure(tmp_path: Path) -> None:
    doc = tmp_path / "doc.md"
    doc.write_text(
        "Load `procedures/definitely-not-a-real-procedure.md`.\n",
        encoding="utf-8",
    )

    findings = s.detect_semantic_drift([doc])

    assert any("missing backticked procedure target" in finding for finding in findings)


def test_frontier_expiry_is_checked_with_explicit_artifact_docs(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    frontier = tmp_path / "llm-ops.REFERENCE.md"
    frontier.write_text("Next review: 2000-01-01.\n", encoding="utf-8")
    doc = tmp_path / "AGENTS.md"
    doc.write_text("# Rules\n", encoding="utf-8")
    monkeypatch.setattr(s, "PROCEDURES_DIR", tmp_path)

    assert s.detect_semantic_drift([doc], root_doc=doc) == []
    findings = s.detect_semantic_drift([doc], root_doc=doc, require_current_frontier=True)
    assert any("model frontier review is expired" in finding for finding in findings)


def test_model_frontier_review_date_matches_near_term_refresh_gate() -> None:
    frontier = (s.PROCEDURES_DIR / "llm-ops.REFERENCE.md").read_text(
        encoding="utf-8"
    )
    import re

    refreshed = re.search(r"Last refreshed: (\d{4}-\d{2}-\d{2})", frontier)
    review = re.search(r"Next review: (\d{4}-\d{2}-\d{2})", frontier)
    assert refreshed and review
    review_days = (date.fromisoformat(review[1]) - date.fromisoformat(refreshed[1])).days
    assert 7 <= review_days <= 31


def test_model_frontier_prices_match_blended_cost_and_sort_order() -> None:
    frontier = (s.PROCEDURES_DIR / "llm-ops.REFERENCE.md").read_text(
        encoding="utf-8"
    )
    rows: list[tuple[str, float, float, float]] = []
    for line in frontier.splitlines():
        if not line.startswith("| `"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        rows.append(
            (cells[0].strip("`"), float(cells[2]), float(cells[3]), float(cells[4]))
        )

    assert rows, "expected active model rows in llm-ops.REFERENCE.md"

    blended_values: list[float] = []
    for _model_id, input_price, output_price, blended in rows:
        expected_blended = round((6 * input_price + output_price) / 7, 2)
        assert blended == expected_blended
        blended_values.append(blended)
    assert blended_values == sorted(blended_values)


def test_detect_frontier_cliff_drift_flags_expired_row_and_marker(tmp_path: Path) -> None:
    frontier = tmp_path / "model-frontier.REFERENCE.md"
    frontier.write_text(
        "**Last refreshed: 2026-11-25. Next review: 2026-12-25.**\n"
        "| `model-a` | Google | 2.00 | 10.00 | 3.14 | 1M | intro price thru 2026-11-30 | 2026-11-25 | src |\n"
        "| `model-b` | Google | 3.00 | 15.00 | 4.71 | 1M | intro price through 2026-12-10 | 2026-11-25 | src |\n"
        "<!-- cliff: 2026-12-01 model-a standard pricing -->\n"
        "<!-- review-by: 2026-12-20 check model-b -->\n",
        encoding="utf-8",
    )
    findings = s.detect_frontier_cliff_drift(frontier, today=date(2026, 12, 3))
    assert len(findings) == 2
    assert any("model-a" in f and "thru 2026-11-30" in f for f in findings)
    assert any("2026-12-01" in f and "standard pricing" in f for f in findings)
    assert not s.detect_frontier_cliff_drift(frontier, today=date(2026, 11, 29))


def test_unmanaged_command_artifacts_are_orphans(tmp_path: Path) -> None:
    commands = tmp_path / "commands"
    skills = tmp_path / "skills"
    commands.mkdir()
    (skills / "source-command-orphan").mkdir(parents=True)
    (commands / "orphan.md").write_text("orphan", encoding="utf-8")
    (skills / "source-command-orphan" / "SKILL.md").write_text(
        "orphan", encoding="utf-8"
    )
    findings = s.detect_command_orphans(commands, skills)
    assert len(findings) == 2


def _synthetic_guide() -> str:
    parts = ["# Guide\n\nIntro prose that must survive.\n"]
    for k in MARKER_KEYS:
        parts.append(f"<!-- BEGIN:{k} -->\nSTALE PLACEHOLDER {k}\n<!-- END:{k} -->")
    parts.append("\nClosing prose that must survive.\n")
    return "\n".join(parts)


def test_every_section_present_and_nonempty() -> None:
    secs = s.build_guide_sections()
    assert set(secs) == set(MARKER_KEYS)
    for key, body in secs.items():
        assert body.strip(), f"section {key!r} is empty"


def test_skills_section_lists_every_canonical_skill() -> None:
    body = s.build_guide_sections()["skills"]
    present = [n for n in s.OUR_SKILLS if (s.PROCEDURES_DIR / f"{n}.md").exists()]
    assert present, "expected at least one canonical skill"
    for name in present:
        assert name in body
    assert str(len(present)) in body  # the count is rendered and truthful


def test_guide_is_machine_independent_with_empty_project_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(s, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(s, "SCRATCH", tmp_path)
    assert s.detect_guide_drift() == []


def test_project_discovery_excludes_hidden_and_temp_dirs() -> None:
    if not s.SCRATCH.is_dir():
        return
    discovered = {p.name for p in s.project_dirs()}
    for child in s.SCRATCH.iterdir():
        if child.resolve() == s.ROOT_REPO.resolve():
            continue
        if child.is_dir() and (
            child.name.startswith(".")
            or child.name.startswith(s.SKIP_PREFIXES)
            or child.name in s.SKIP_PROJECT_NAMES
            or s.is_linked_git_worktree(child)
        ):
            assert child.name not in discovered


def test_project_discovery_excludes_non_repositories(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repository = tmp_path / "project"
    repository.mkdir()
    (repository / ".git").mkdir()
    (tmp_path / "Example.app").mkdir()
    (tmp_path / "Utilities").mkdir()

    monkeypatch.setattr(s, "SCRATCH", tmp_path)

    assert s.project_dirs() == [repository]


def test_project_discovery_checks_unwired_projects_too() -> None:
    if not s.SCRATCH.is_dir():
        assert s.project_dirs() == []
        return
    expected = {
        child
        for child in s.SCRATCH.iterdir()
        if child.is_dir()
        and (child / ".git").is_dir()
        and not child.name.startswith(".")
        and not child.name.startswith(s.SKIP_PREFIXES)
        and child.name not in s.SKIP_PROJECT_NAMES
        and not s.is_linked_git_worktree(child)
        and child.resolve() != s.ROOT_REPO.resolve()
    }
    assert set(s.project_dirs()) == expected


def test_demo_sandbox_is_preserved_but_excluded_from_active_projects() -> None:
    assert "demo_sandbox" in s.SKIP_PROJECT_NAMES
    assert all(project.name != "demo_sandbox" for project in s.project_dirs())


def test_linked_git_worktree_is_not_treated_as_a_separate_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    primary = tmp_path / "primary-project"
    primary.mkdir()
    (primary / ".git").mkdir()

    linked = tmp_path / "primary-project-feature"
    linked.mkdir()
    (linked / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")

    monkeypatch.setattr(s, "SCRATCH", tmp_path)

    assert s.project_dirs() == [primary]


def test_missing_project_rulebook_is_reported(tmp_path: Path) -> None:
    project = tmp_path / "unwired-project"
    project.mkdir()
    drift = s.detect_wrapper_drift(project)
    assert drift
    assert any("AGENTS.md" in finding for finding in drift)


def test_render_injects_and_preserves_prose() -> None:
    rendered = s.render_guide(_synthetic_guide())
    for key in MARKER_KEYS:
        assert f"<!-- BEGIN:{key} -->" in rendered
        assert f"<!-- END:{key} -->" in rendered
        assert f"STALE PLACEHOLDER {key}" not in rendered
    assert "Intro prose that must survive." in rendered
    assert "Closing prose that must survive." in rendered


def test_render_is_idempotent() -> None:
    once = s.render_guide(_synthetic_guide())
    twice = s.render_guide(once)
    assert s._norm(once) == s._norm(twice)


def test_missing_markers_raise() -> None:
    with pytest.raises(ValueError):
        s.render_guide("# A guide with no markers at all\n")


def test_frontmatter_parses_description_with_colons() -> None:
    fm = s.parse_frontmatter(
        "---\nname: x\ndescription: Do a thing: then another. Use when y.\n---\nbody"
    )
    assert fm["name"] == "x"
    assert fm["description"].startswith("Do a thing: then another.")


def test_first_sentence_truncates_long_text() -> None:
    long = "word " * 100
    out = s.first_sentence(long, cap=40)
    assert len(out) <= 40
    assert out.endswith("…")


def test_artifacts_only_mode_skips_project_wiring() -> None:
    assert not s.includes_project_wiring(["sync_agent_stubs.py", "--artifacts-only"])


def test_artifacts_only_mode_skips_machine_specific_inventory() -> None:
    assert not s.includes_machine_specific_inventory(
        ["sync_agent_stubs.py", "--artifacts-only"]
    )


def test_artifacts_only_check_still_validates_tracked_human_guide() -> None:
    assert s.includes_guide_validation(
        ["sync_agent_stubs.py", "--check", "--artifacts-only"]
    )
    assert not s.includes_guide_validation(["sync_agent_stubs.py", "--artifacts-only"])


def test_generated_project_wrappers_are_import_only() -> None:
    assert s.claude_stub("AGENTS.md") == "# Claude Code\n\n@./AGENTS.md\n"
    assert s.GEMINI_STUB == "# Gemini\n\n@./AGENTS.md\n"


def test_legacy_generated_wrapper_is_refreshable(tmp_path: Path) -> None:
    wrapper = tmp_path / "CLAUDE.md"
    wrapper.write_text(
        "# Claude Code\n\n@./AGENTS.md\n\n"
        "Claude Code: this imports the repo rulebook.\n",
        encoding="utf-8",
    )
    assert s.generated_wrapper_needs_update(wrapper, s.claude_stub("AGENTS.md"))


# ----- Inverted graph: procedures/ is canonical; Claude artifacts are generated FROM it -----


def test_claude_artifacts_cover_skills_and_generate_no_agents() -> None:
    arts = s.build_claude_artifacts()
    for name in s.OUR_SKILLS:
        if (s.PROCEDURES_DIR / f"{name}.md").exists():
            assert s.SKILLS_DIR / name / "SKILL.md" in arts
    assert not any(path.parent == s.AGENTS_DIR for path in arts)
    assert s.COMMANDS_DIR / "harden.md" not in arts
    assert all(content.strip() for content in arts.values())


def test_context_engineering_requires_dispositions_and_representative_routes() -> None:
    procedure = (s.PROCEDURES_DIR / "context-engineering.md").read_text(
        encoding="utf-8"
    )
    for disposition in ("keep", "move", "merge", "replace", "delete"):
        assert f"**{disposition}**" in procedure
    for route in (
        "simple change",
        "material feature",
        "frontend change",
        "high-risk operation",
    ):
        assert route in procedure
    assert "every relative reference is reachable" in procedure


def test_claude_artifacts_preserve_source_body_and_link_owners() -> None:
    """The inversion's core invariant: a generated Claude artifact is byte-for-byte its procedures/
    source (only the directory layout is remapped). This is what makes the round-trip lossless."""
    arts = s.build_claude_artifacts()
    for name in s.OUR_SKILLS:
        src = s.PROCEDURES_DIR / f"{name}.md"
        if src.exists():
            assert _body_without_link_targets(arts[s.SKILLS_DIR / name / "SKILL.md"]) == _body_without_link_targets(src.read_text())
    ref = s.PROCEDURES_DIR / "llm-ops.REFERENCE.md"
    if ref.exists():
        assert arts[s.SKILLS_DIR / "llm-ops" / ref.name] == ref.read_text(
            encoding="utf-8", errors="replace"
        )
        assert s.SKILLS_DIR / "llm-ops" / "REFERENCE.md" not in arts


def test_codex_skill_artifacts_preserve_source_body_and_link_owners() -> None:
    arts = s.build_codex_skill_artifacts()
    for name in s.OUR_SKILLS:
        src = s.PROCEDURES_DIR / f"{name}.md"
        if src.exists():
            target = s.CODEX_SKILLS_DIR / name / "SKILL.md"
            assert _body_without_link_targets(arts[target]) == _body_without_link_targets(src.read_text())
    ref = s.PROCEDURES_DIR / "llm-ops.REFERENCE.md"
    if ref.exists():
        target = s.CODEX_SKILLS_DIR / "llm-ops" / ref.name
        assert arts[target] == ref.read_text(encoding="utf-8", errors="replace")
        assert s.CODEX_SKILLS_DIR / "llm-ops" / "REFERENCE.md" not in arts


def test_antigravity_skill_artifacts_preserve_source_except_link_targets() -> (
    None
):
    arts = s.build_antigravity_skill_artifacts()
    for name in s.OUR_SKILLS:
        src = s.PROCEDURES_DIR / f"{name}.md"
        if src.exists():
            target = s.ANTIGRAVITY_SKILLS_DIR / name / "SKILL.md"
            expected = src.read_text(encoding="utf-8", errors="replace")
            assert _body_without_link_targets(arts[target]) == _body_without_link_targets(expected)
    ref = s.PROCEDURES_DIR / "llm-ops.REFERENCE.md"
    if ref.exists():
        target = s.ANTIGRAVITY_SKILLS_DIR / "llm-ops" / ref.name
        assert arts[target] == ref.read_text(encoding="utf-8", errors="replace")
        assert s.ANTIGRAVITY_SKILLS_DIR / "llm-ops" / "REFERENCE.md" not in arts
    assert (
        s.build_antigravity_skill_config()
        == json.dumps({"entries": [{"path": str(s.ANTIGRAVITY_SKILLS_DIR)}]}, indent=2)
        + "\n"
    )


def test_progressive_disclosure_skills_are_generated_for_both_runtimes() -> None:
    names = {
        "agent-operations",
        "cleanup",
        "llm-ops",
        "machine-operations",
    }
    assert names <= set(s.OUR_SKILLS)
    claude = s.build_claude_artifacts()
    codex = s.build_codex_skill_artifacts()
    for name in names:
        source = s.PROCEDURES_DIR / f"{name}.md"
        assert source.exists()
        assert s.SKILLS_DIR / name / "SKILL.md" in claude
        assert s.CODEX_SKILLS_DIR / name / "SKILL.md" in codex


def test_retired_generated_skill_is_exactly_detected_and_pruned(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    roots = {
        "SKILLS_DIR": tmp_path / "claude",
        "CODEX_SKILLS_DIR": tmp_path / "codex",
        "LEGACY_CODEX_SKILLS_DIR": tmp_path / "legacy-codex",
        "ANTIGRAVITY_SKILLS_DIR": tmp_path / "antigravity",
    }
    for name, root in roots.items():
        monkeypatch.setattr(s, name, root)
    monkeypatch.setattr(s, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(s, "COMMANDS_DIR", tmp_path / "commands")
    retired = roots["SKILLS_DIR"] / "design-conformance-audit" / "SKILL.md"
    legacy_retired = (
        roots["LEGACY_CODEX_SKILLS_DIR"] / "design-conformance-audit" / "SKILL.md"
    )
    unrelated = roots["SKILLS_DIR"] / "personal-skill" / "SKILL.md"
    retired.parent.mkdir(parents=True)
    legacy_retired.parent.mkdir(parents=True)
    unrelated.parent.mkdir(parents=True)
    retired.write_text("retired", encoding="utf-8")
    legacy_retired.write_text("retired", encoding="utf-8")
    unrelated.write_text("keep", encoding="utf-8")

    assert s.detect_retired_skill_artifact_drift("claude")
    assert s.detect_retired_skill_artifact_drift("legacy-codex")
    assert s.materialize_retired_skill_artifacts("claude", dry=True) == [
        f"remove retired {retired}"
    ]
    assert retired.exists()
    s.materialize_retired_skill_artifacts("claude", dry=False)
    s.materialize_retired_skill_artifacts("legacy-codex", dry=False)
    assert not retired.exists()
    assert not legacy_retired.exists()
    assert unrelated.read_text(encoding="utf-8") == "keep"
    assert not s.detect_retired_skill_artifact_drift("claude")
    assert not retired.parent.exists()

    # A pruned skill loses its SKILL.md, its packaged references, and its emptied directory;
    # a retired command loses its file. A file the generator never wrote stays.
    pruned = roots["SKILLS_DIR"] / "code-change"
    pruned.mkdir()
    for name in ("SKILL.md", "code-change.REVIEW.md"):
        (pruned / name).write_text("generated", encoding="utf-8")
    command = s.COMMANDS_DIR / "sync-agent-stubs.md"
    command.parent.mkdir()
    command.write_text("generated", encoding="utf-8")
    kept_dir = roots["SKILLS_DIR"] / "frontend-quality"
    kept_dir.mkdir()
    (kept_dir / "SKILL.md").write_text("generated", encoding="utf-8")
    (kept_dir / "notes.md").write_text("owner file", encoding="utf-8")
    s.materialize_retired_skill_artifacts("claude", dry=False)
    assert not pruned.exists()
    assert not command.exists() and command.parent.is_dir()
    assert not (kept_dir / "SKILL.md").exists()
    assert (kept_dir / "notes.md").read_text(encoding="utf-8") == "owner file"
    assert not s.detect_retired_skill_artifact_drift("claude")


def test_retired_generated_agents_are_exactly_pruned(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(s, "AGENTS_DIR", tmp_path)
    retired = tmp_path / "infra-sre.md"
    unrelated = tmp_path / "personal-agent.md"
    retired.write_text("retired", encoding="utf-8")
    unrelated.write_text("keep", encoding="utf-8")

    assert s.detect_retired_agent_artifact_drift()
    s.materialize_retired_agent_artifacts(dry=False)
    assert not retired.exists()
    assert unrelated.read_text(encoding="utf-8") == "keep"
    assert not s.detect_retired_agent_artifact_drift()


def test_obsolete_generated_skill_sibling_is_exactly_pruned(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    root = tmp_path / "claude"
    monkeypatch.setattr(s, "SKILLS_DIR", root)
    obsolete = root / "llm-ops" / "REFERENCE.md"
    canonical = root / "llm-ops" / "llm-ops.REFERENCE.md"
    unrelated = root / "llm-ops" / "notes.md"
    obsolete.parent.mkdir(parents=True)
    obsolete.write_text("obsolete alias", encoding="utf-8")
    canonical.write_text("canonical", encoding="utf-8")
    unrelated.write_text("keep", encoding="utf-8")

    assert str(obsolete) in s.detect_obsolete_skill_sibling_drift("claude")[0]
    s.materialize_obsolete_skill_siblings("claude", dry=False)
    assert not obsolete.exists()
    assert canonical.read_text(encoding="utf-8") == "canonical"
    assert unrelated.read_text(encoding="utf-8") == "keep"
    assert not s.detect_obsolete_skill_sibling_drift("claude")


def test_guide_omits_retired_discovery_and_legacy_scaffold_framework(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(s, "project_dirs", lambda: [])
    sections = s.build_guide_sections()
    assert "design-conformance-audit" not in sections["skills"]
    assert "design-conformance-audit.md" not in sections["procedures"]
    assert "machine-operations" in sections["skills"]
    assert "frontend-quality" not in sections["skills"]
    assert "Radix" not in sections["skills"]


def test_llm_ops_details_are_progressively_disclosed() -> None:
    main = (s.PROCEDURES_DIR / "llm-ops.md").read_text(encoding="utf-8")
    source = s.PROCEDURES_DIR / "llm-ops.REFERENCE.md"
    assert source.exists()
    assert "[llm-ops.REFERENCE.md](llm-ops.REFERENCE.md)" in main
    assert s.SKILLS_DIR / "llm-ops" / "llm-ops.REFERENCE.md" in s.build_claude_artifacts()
    assert (
        s.CODEX_SKILLS_DIR / "llm-ops" / "llm-ops.REFERENCE.md"
        in s.build_codex_skill_artifacts()
    )


def test_prefixed_reference_links_resolve_in_generated_skills() -> None:
    claude = s.build_claude_artifacts()
    codex = s.build_codex_skill_artifacts()
    antigravity = s.build_antigravity_skill_artifacts()
    assert s.SKILLS_DIR / "llm-ops" / "llm-ops.REFERENCE.md" in claude
    assert s.CODEX_SKILLS_DIR / "llm-ops" / "llm-ops.REFERENCE.md" in codex
    assert s.ANTIGRAVITY_SKILLS_DIR / "llm-ops" / "llm-ops.REFERENCE.md" in antigravity


@pytest.mark.machine
def test_live_tree_has_no_artifact_or_doc_path_drift() -> None:
    """After a sync the generated Claude tree matches procedures/, and no rulebook doc names the
    hooks dir with a stale leading dot. These are the guards the pre-push --check relies on."""
    assert s.detect_artifact_drift() == []
    assert s.detect_codex_skill_drift() == []
    assert s.detect_antigravity_skill_drift() == []
    assert s.detect_doc_path_drift() == []


@pytest.mark.machine
def test_generated_claude_files_use_lf_newlines() -> None:
    """Path.write_text CRLF-translates on Windows; the generator writes raw LF bytes so the Claude
    artifacts stay byte-identical to their LF procedures/ sources. Guard that regression."""
    targets = list(s.SKILLS_DIR.glob("*/SKILL.md")) + list(s.AGENTS_DIR.glob("*.md"))
    targets += list(s.CODEX_SKILLS_DIR.glob("*/SKILL.md"))
    targets += list(s.ANTIGRAVITY_SKILLS_DIR.glob("*/SKILL.md"))
    targets += [
        p
        for p in (s.GEMINI_MD, s.GUIDE_PATH)
        if p.exists()
    ]
    assert targets, "expected generated Claude artifacts on disk"
    offenders = [str(p) for p in targets if b"\r" in p.read_bytes()]
    assert not offenders, (
        f"CR bytes (CRLF) in generated artifacts — generator must write LF: {offenders}"
    )
