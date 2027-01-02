---
name: design-principles
description: Tie-breakers for agent-instructions engineering, skill/procedure, and policy decisions. Use when weighing tradeoffs, adding or retiring rules/skills/hooks, auditing context bloat, or handling /correct and /reflect.
---

# Design principles (`agent-instructions`)

These settle judgment calls that `snippets/check_public_boundary.py`, `snippets/test_global_layer_budget.py`, `snippets/sync_agent_stubs.py --check`, and `pytest` cannot decide alone.

When two principles conflict, the earlier item wins:
1. Public-boundary and secret safety (zero private state, zero leaked credentials)
2. Owner authority and canonical live-host sovereignty
3. Mechanical enforcement over prose
4. Deletion, simplicity, and context-budget discipline
5. Cross-runtime / cross-OS portability and active sibling compatibility (`fleetllm`, `githooks`, `snippets/linear_cli.py`)

## 1. Enforce at the highest tier that works
For recurring agent mistakes (`≥2` occurrences or `/correct`), climb the ladder before adding prose:
1. **Architecture:** one state owner; delete dead or legacy patterns.
2. **Types:** make invalid states unrepresentable.
3. **Lint or CI check:** deterministic failure naming the fix.
4. **Behavior test:** fails when observable behavior breaks.
5. **Prose last:** one concise negative constraint at the narrowest owner; delete once a check carries it.

## 2. Bias toward deletion and budget discipline
- Global `GLOBAL.md`, `AGENTS.md`, and `OUR_SKILLS` caps live in `snippets/test_global_layer_budget.py`. Never raise a cap without removing prose or presenting new evidence under `.agents/skills/empirical-research/SKILL.md`.
- Keep each sibling `AGENTS.md` minimal (`<= 2 KB` default; `<= 1 KB` in simple repos) and wrappers to `@./AGENTS.md`.
- When deleting or merging a rule/procedure, record the surviving owner so safety or authority boundaries never vanish silently.
- State each load-bearing fact once using exact symbols/paths/commands; avoid AI-slop filler or restating what `GLOBAL.md` already owns.

## 3. Scope `/correct` and `/reflect` narrowly
- For `/correct`, fix the owning check or narrowest procedure/skill; do not expand a focused edit into a fleet-wide rewrite without owner sign-off.
- For `/reflect`, inspect only the active workspace transcript and route durable lessons to their canonical owner. Do not rewrite historical worktrees en masse.

## 4. Automate vs. ask
- **Act directly on a branch:** delete proven-unused shims/scaffolding/stale docs, tighten deterministic checks, fix sync/hook/path bugs, and trim duplicate prose.
- **Ask the owner first:** changing `GLOBAL.md` authority or safety clauses, raising any budget cap, retiring an owner-invoked skill (`/cleanup`, `/arena`, `/swarm`, `/ketchup`), changing default fleet model routing, or running live multi-model ablations.
