from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROCEDURES = ROOT / "procedures"


def _text(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def test_global_contract_keeps_the_rules_no_check_can_carry() -> None:
    global_rules = _text("GLOBAL.md")
    local = _text("AGENTS.md")
    machine = _text("procedures/machine-operations.md")
    lowered = global_rules.lower()
    # The secret, live-host, and destructive-action rules stay in the contract.
    assert "never expose or commit credentials" in lowered
    assert "canonical host owns live state" in lowered
    assert "does not authorize a fallback" in lowered
    assert "irreversible or hard-to-recover action" in lowered
    assert "do not switch branches or discard changes" in lowered
    assert "procedures/machine-operations.md" in global_rules
    assert "sync_agent_stubs.py" in local
    assert "OPENROUTER_API_KEY" not in global_rules
    assert "LINEAR_API_KEY" not in global_rules
    assert "<private-state-root>/operations/HOSTS.md" in machine
    assert "AGENT_INSTRUCTIONS_PRIVATE_STATE_ROOT" in machine


def test_representative_route_matrix_is_complete() -> None:
    # Decision trajectories, not prose snapshots. Each expected owner must exist.
    cases = {
        "short-answer-prevents-fanout": "agent-operations",
        "experimental-personal-llm": "llm-ops",
        "cheaper-model-promotion": "llm-ops",
        "independent-task-judgment": "agent-operations",
        "historical-contract-conflict": "context-engineering",
        "credential-or-host-route": "machine-operations",
        "end-of-session": "cleanup",
    }
    for owner in set(cases.values()):
        assert (PROCEDURES / f"{owner}.md").is_file(), owner
        assert f"]({owner}.md)" in _text("procedures/INDEX.md"), owner



def test_interaction_outcome_corpus_covers_observed_failure_modes() -> None:
    path = ROOT / "evals" / "agent_system" / "interaction_outcome_cases.jsonl"
    cases = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    ids = {case["case_id"] for case in cases}
    assert {
        "decision-first-advice",
        "cross-task-objective-preservation",
        "huntdesk-crm-sync-scope",
        "huntdesk-company-axes",
        "crd-resource-handoff",
        "truthful-archive-readiness",
        "matched-alpha-precision",
    } <= ids
    assert {
        "archive-ready-positive",
        "huntdesk-broad-inbox-authorized",
        "distributed-adoption-positive",
        "crd-release-positive",
        "alpha-reconciled-positive",
        "angel-approved-publication",
        "blog-live-edit-authorized",
        "resume-unsupported-claim",
        "reading-simulator-boundary",
        "company-tracked-inactive",
        "maintenance-preview-authority",
        "cross-task-relevant-dependency",
        "wealthplan-private-scenario",
    } <= ids
    for case in cases:
        assert case["context"] and case["request"]
        assert case["instruction_paths"]
        assert case["must_include"] and case["must_avoid"]


def test_instruction_quality_cases_cover_initiative_and_its_boundaries() -> None:
    cases = [json.loads(line) for line in _text("evals/agent_system/interaction_outcome_cases.jsonl").splitlines() if line]
    ids = {case["case_id"] for case in cases}
    assert {
        "internal-rename-positive", "layout-replacement-positive", "six-citations-no-facets",
        "changed-golden-expectation", "unexplained-golden-drift", "bounded-prototype-positive",
        "intent-over-bug", "adjacent-scope-boundary", "ambiguous-cleanup-clarification",
        "proactive-parallel-discovery", "phase-transition-redelegation",
        "trivial-work-stays-rooted", "worker-result-needs-root-judgment",
        "decomposition-decision-before-fanout", "substantive-fanout-negative-economics",
        "overlapping-writes-serialize", "cheapest-qualified-worker",
    } <= ids
    for case in cases:
        assert "agent-instructions/GLOBAL.md" in case["instruction_paths"]
        assert "agent-instructions/AGENTS.md" not in case["instruction_paths"]
