---
name: context-engineering
description: Audit or rewrite AGENTS.md, CLAUDE.md, GEMINI.md, prompts, skills, tool schemas, or memory placement. Use for context bloat, rule conflicts, /correct, or /reflect.
---

# Context engineering

Bias toward removal and simplification. Frontier reasoning models perform best with concise negative constraints and non-inferable local gotchas; aspirational prose, recoverable codebase tours, and multi-layer process rules degrade task accuracy and inflate cost. Read [context-engineering.REFERENCE.md](context-engineering.REFERENCE.md) when model-specific API gotchas or `unslop` prose rules apply.

## Audit and placement

1. Inventory the full assembled context (global rules, project `AGENTS.md`, wrappers, skills, plugins, MCP tools, memory).
2. Assign every item a disposition: **keep**, **move**, **merge**, **replace**, or **delete**. Record the surviving owner when deleting so safety or authority boundaries never vanish silently.
3. Enforce recurring agent mistakes (`≥2` occurrences or `/correct`) at the highest tier that works before adding prose:
   1. **Architecture:** one state owner, delete dead/legacy patterns.
   2. **Types:** make invalid states unrepresentable.
   3. **Lint or CI check:** deterministic error naming the fix.
   4. **Behavior test:** fails when observable behavior breaks.
   5. **Prose last:** one concise rule at the narrowest owner; delete once a check carries it.
4. Keep `GLOBAL.md` strictly to authority, secrets, live-state boundaries, and owner reporting style (capped by `snippets/test_global_layer_budget.py`). Keep each project `AGENTS.md` minimal (exact test gates and non-inferable invariants), guarded by a repo CI byte-budget test (`<= 2 KB` by default; aim for `<= 1 KB` in simple repos). Never raise a cap without removing prose or adding a check. Place on-demand human/chat runbooks outside `AGENTS.md`. Keep runtime wrappers to `@./AGENTS.md`.
5. For `/reflect`, inspect only the active workspace transcript and route durable lessons to their owning canonical procedure or check.

## Validate

Change one instruction group at a time. Before expanding a focused edit into a fleet-wide rewrite or expensive multi-model eval, confirm scope with the owner. Validate representative affected routes (`simple change`, `material feature`, `frontend change`, `high-risk operation`), regenerate adapters, run deterministic tests, and confirm every relative reference is reachable in each generated layout.
