# Your agent system — human guide

A one-page map of what you have and when it fires. **This file is for you, not the agents** — no tool loads it into context (only `AGENTS.md`/`CLAUDE.md`/`GEMINI.md` auto-load).

The **inventory tables** below (skills · procedures) are **auto-generated** from tracked repository files by `snippets/sync_agent_stubs.py` between `<!-- BEGIN:… -->` / `<!-- END:… -->` markers. Everything *outside* the markers is hand-written prose.

## The mental model

- **`GLOBAL.md`** = the canonical cross-project contract (authority, secrets, live-state boundaries, and reporting style). Sync embeds it into each runtime's global rules.
- **`AGENTS.md`** = each repository's compact local rulebook: exact test gates and non-inferable domain invariants.
- **`CLAUDE.md`** / **`GEMINI.md`** = thin `@./AGENTS.md` wrappers.
- **`procedures/`** = canonical markdown workflows compiled into runtime skills. If native skill discovery is unavailable, [procedure routing](procedures/INDEX.md) selects the workflow.

## Skills — say the trigger, the agent does the thing

<!-- BEGIN:skills -->
**4 shared skills** — say the trigger, the agent runs the procedure.

| Skill | What it does |
|---|---|
| **agent-operations** | Dispatch bounded workers, run /arena or /swarm, coordinate shared checkouts or quotas, summarize via /ketchup, or run blind independent review. |
| **cleanup** | Clean up session-owned disposable files, worktrees, processes, and redundant storage while keeping what is needed for reconstruction. |
| **llm-ops** | Govern application LLM calls (single entry point, fleet routing, schemas, ledgers, evals), cheapest-at-parity model selection, pricing, and /refresh-… |
| **machine-operations** | Resolve Mac credential sources (OpenRouter, Linear, Gemini), HTTP secret redaction, or live-host authority before cross-machine work. |
<!-- END:skills -->

## What happens automatically (no action needed)

- **On `git commit`** → `githooks/pre-commit` blocks credential files and suspected hardcoded secrets without printing their values, composing any local `.githooks/pre-commit`.
- **On `git push`** → `githooks/pre-push` runs any local `.githooks/pre-push`; inside `agent-instructions` (main checkout or linked worktrees), it also runs the public-boundary check, generated-artifact check, and `pytest` for `snippets` and `packages/fleetllm`.
- Hooks live in `githooks/` and are wired per-repo via `core.hooksPath` by `snippets/sync_agent_stubs.py`.

## Procedures — the tool-neutral export

<!-- BEGIN:procedures -->
**8 files** in `procedures/` — the **canonical, tool-neutral source**. `sync_agent_stubs.py` generates 4 shared Claude, Codex, and Antigravity skills FROM these, so every runtime reads the same markdown Claude runs:

`INDEX.md`, `agent-operations.md`, `cleanup.md`, `context-engineering.REFERENCE.md`, `context-engineering.md`, `llm-ops.REFERENCE.md`, `llm-ops.md`, `machine-operations.md`
<!-- END:procedures -->

## Adding a new project

1. Add a concise `AGENTS.md` with exact validation commands and non-inferable local boundaries.
2. Run `python3 snippets/sync_agent_stubs.py` to generate thin `CLAUDE.md`/`GEMINI.md` wrappers and wire `githooks/`.

## Moving the source checkout

Regenerate adapters after moving this repository so generated global links resolve to its current location. Keep the checkout outside runtime configuration directories (for example, not directly inside `~/.gemini`). See [the installation notes](README.md#runtime-installation-and-relocation).
