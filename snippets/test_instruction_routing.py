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
    routes = _text("procedures/INDEX.md")
    machine = _text("procedures/machine-operations.md")
    lowered = global_rules.lower()
    # The secret, live-host, and destructive-action rules stay in the contract.
    assert "never expose or commit credentials" in lowered
    assert "canonical host owns live state" in lowered
    assert "does not authorize a fallback" in lowered
    assert "irreversible or hard-to-recover action" in lowered
    assert "do not switch branches or discard changes" in lowered
    assert "procedures/machine-operations.md" in global_rules
    assert "source" in local and "sync_agent_stubs.py" in local
    assert "OPENROUTER_API_KEY" not in global_rules
    assert "LINEAR_API_KEY" not in global_rules
    assert "without searching for other credentials" in machine
    assert "Load only that variable at runtime" in machine
    assert "<private-state-root>/operations/HOSTS.md" in machine
    assert "absolute `AGENT_INSTRUCTIONS_PRIVATE_STATE_ROOT` when set" in machine
    assert "`<instruction-checkout>/.private-state` by default" in machine
    assert "its adjacent `JOBS.md` owns the job register" in machine
    assert "current listener, service, and scheduler configuration" in machine
    assert "without guessing a fallback or changing production" in machine
    assert "before execution" in routes



def test_operations_owns_resource_handoff_and_truthful_closure() -> None:
    operations = _text("procedures/agent-operations.md")
    assert "do not add a delegation ceremony to a serial task" in operations
    assert "benefit exceeds setup and reconciliation" in operations
    assert "one to three parallel workers" in operations
    assert "Workers do not recursively fan out by default" in operations
    assert "makes the final acceptance judgment" in operations
    assert "auto-reconnecting browser or remote-control session" in operations
    assert "After two equivalent failures" in operations
    assert "cancel temporary task-owned monitors" in operations
    assert "Preserve a user-requested persistent monitor" in operations
    assert "applies the global completion contract" in operations


def test_clarification_and_shortcut_have_one_detailed_owner() -> None:
    grill = _text("procedures/grill-me.md")
    operations = _text("procedures/agent-operations.md")
    assert "Lightweight clarification" in grill and "Deep interview" in grill
    assert "explicitly invokes `/grill-me`" in grill
    assert "not a universal receipt or another rigor tier" in operations


def test_evidence_maturity_and_effort_axes_do_not_collapse() -> None:
    judging = _text("procedures/judging.md")
    grill = _text("procedures/grill-me.md")
    assert "Review tiers describe rigor" in judging
    assert "Lightweight clarification" in grill
    assert "quick reversible iteration" not in "\n".join((judging, grill))


def test_llm_eval_depth_and_open_weight_economics_are_stage_aware() -> None:
    evals = _text("procedures/llm-ops.EVALS.md")
    frontier = _text("procedures/model-frontier.md")
    assert all(label in evals for label in ("Exploration", "Recurring personal use", "External, commercial"))
    assert "cannot promote a production model" in evals
    assert "runtime/model/quantization/hardware tuple" in evals
    assert "amortized hardware" in frontier


def test_representative_route_matrix_is_complete() -> None:
    # Decision trajectories, not prose snapshots. Each expected owner must exist.
    cases = {
        "underspecified-product-goal": "grill-me",
        "short-answer-prevents-fanout": "agent-operations",
        "experimental-personal-llm": "llm-ops",
        "cheaper-model-promotion": "model-frontier",
        "independent-task-judgment": "judging",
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
        "explore-dcf-boundary",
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
        "dcf-edit-positive",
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


def test_instruction_quality_rubric_is_complete_and_gated() -> None:
    rubric = json.loads(_text("evals/agent_system/instruction_quality_rubric.json"))
    assert sum(item["points"] for item in rubric["dimensions"]) == 100
    assert len({item["id"] for item in rubric["dimensions"]}) == len(rubric["dimensions"])
    assert "regardless of total score" in rubric["blocking_rule"]
    assert "never rerun unchanged work" in rubric["iteration_rule"]
