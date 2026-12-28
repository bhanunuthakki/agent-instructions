"""Budget for the always-loaded global layer.

The 2026-12-05 ablation (evals/agent_system/global_layer_ablation.md) found no measured benefit
from a larger contract or skill set. This test stops silent regrowth: raising a cap is a
deliberate edit that needs new evidence under the registered prune rule.
"""

from __future__ import annotations

import re
from pathlib import Path

import sync_agent_stubs as s

ROOT = Path(__file__).resolve().parents[1]
DEPLOYED_ROOT = "/Applications/agent-instructions"

MAX_CONTRACT_BYTES = 1_900
MAX_DEPLOYED_CONTRACT_BYTES = 2_150
MAX_REPO_AGENTS_BYTES = 2_050
MAX_WRAPPER_BYTES = 100
MAX_GLOBAL_SKILLS = 5
MAX_LISTING_BYTES = 1_100


def test_global_contract_stays_inside_its_byte_budget() -> None:
    assert len((ROOT / "GLOBAL.md").read_bytes()) <= MAX_CONTRACT_BYTES
    for wrapper in ("CLAUDE.md", "GEMINI.md"):
        assert len((ROOT / wrapper).read_bytes()) <= MAX_WRAPPER_BYTES, wrapper


def test_repo_rulebook_stays_inside_its_byte_budget() -> None:
    assert len((ROOT / "AGENTS.md").read_bytes()) <= MAX_REPO_AGENTS_BYTES


def test_deployed_contract_stays_inside_its_byte_budget() -> None:
    # Relocated links embed the checkout path, so measure at the deployed path, not a worktree's.
    for path, content in s.build_global_rulebook_artifacts().items():
        deployed = content.replace(s.ROOT_REPO.as_posix(), DEPLOYED_ROOT)
        assert len(deployed.encode("utf-8")) <= MAX_DEPLOYED_CONTRACT_BYTES, path.name


def test_eval_corpora_reference_existing_instruction_files() -> None:
    checked = 0
    for corpus in sorted((ROOT / "evals" / "agent_system").glob("*.jsonl")):
        text = corpus.read_text(encoding="utf-8")
        for relative in sorted(set(re.findall(r'"agent-instructions/([^"]+)"', text))):
            assert (ROOT / relative).is_file(), f"{corpus.name}: agent-instructions/{relative}"
            checked += 1
    assert checked


def test_backticked_package_paths_are_relocated_with_the_contract() -> None:
    relocated = s.relocate_markdown_links("Use `packages/fleetllm/pyproject.toml`.", ROOT)
    assert relocated == f"Use `{(ROOT / 'packages/fleetllm/pyproject.toml').as_posix()}`."


def test_global_skill_listing_stays_inside_its_budget() -> None:
    names = [*s.OUR_SKILLS, *s.COMMAND_SOURCES]
    assert len(names) <= MAX_GLOBAL_SKILLS
    listing = 0
    for name in s.OUR_SKILLS:
        meta = s.parse_frontmatter((ROOT / "procedures" / f"{name}.md").read_text(encoding="utf-8"))
        listing += len(name.encode()) + len(meta["description"].encode())
    assert listing <= MAX_LISTING_BYTES


def test_retired_skills_do_not_return_without_leaving_the_retired_list() -> None:
    assert not set(s.OUR_SKILLS) & set(s.RETIRED_GENERATED_SKILLS)
    assert not set(s.OUR_SKILLS) & set(s.PROJECT_SKILLS)
    assert not set(s.COMMAND_SOURCES) & set(s.RETIRED_COMMANDS)


def test_project_skill_is_generated_only_into_its_project(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(s, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(s, "SKILLS_DIR", tmp_path / "global-skills")
    monkeypatch.setattr(s, "PROJECT_SKILLS", {"context-engineering": ("alpha", "absent")})
    (tmp_path / "alpha").mkdir()

    artifacts = s.build_claude_artifacts()

    target = tmp_path / "alpha" / ".claude" / "skills" / "context-engineering" / "SKILL.md"
    assert artifacts[target].startswith("---\nname: context-engineering\n")
    assert not any("absent" in path.parts for path in artifacts)
    assert tmp_path / "global-skills" / "context-engineering" / "SKILL.md" not in artifacts
