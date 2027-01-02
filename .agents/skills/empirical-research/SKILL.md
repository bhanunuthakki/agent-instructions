---
name: empirical-research
description: Empirically evaluate instruction edits, skill/routing changes, or model-policy proposals against design-principles and project-goals. Use before raising context budgets, adding global prose, or promoting model/routing changes.
---

# Empirical research (`agent-instructions`)

Test proposed instruction or routing changes empirically before expanding the contract. Do not duplicate eval math or routing rules owned by `procedures/llm-ops.md` or `evals/agent_system/global_layer_ablation.md`.

## 1. Pre-register before running
- Write down the hypothesis, target failure mode, owning principle/goal, and exact prune/keep rule before running a candidate (default global-layer prune rule: `evals/agent_system/global_layer_ablation.md`).
- Never fish for passes by rerunning an unchanged revision.

## 2. Pick the cheapest valid tier
1. **Deterministic check or unit test (preferred):** `check_public_boundary.py`, `sync_agent_stubs.py --check --artifacts-only`, `pytest snippets -m "not machine"`, `packages/fleetllm/tests`. Always use this when the invariant is structural or syntactic.
2. **Single-turn advisory eval:** `snippets/interaction_outcome_eval.py` (plus `--qualify-pair` when calibrating a judge) for wording/authority regressions. Explicitly state that single-turn prose evals do not prove live multi-turn tool behavior.
3. **Blinded end-to-end worktree ablation:** follow `evals/agent_system/global_layer_ablation.md` (clean worktrees, real tool runs, blind pairwise scoring). Required before raising any global budget cap or adding global prose/skills.

## 3. Statistical & blind-judging discipline
Follow `procedures/llm-ops.md` for incumbent noise-floor repeats (cache off), `fleetllm.evals.stats.within_group_sd`, brand-blind dual-order pairwise judging, minimum case counts, and honest evidence limits.

## 4. Evidence hygiene
Keep raw transcripts, model outputs, and receipts in ignored `.tmp/` or `.private-state/`. Commit only distilled decisions, deterministic tests, or updated corpus cases.
