# Your agent system — human guide

A one-page map of what you have and when it fires. **This file is for you, not the agents** — no tool loads it into context (only `AGENTS.md`/`CLAUDE.md`/`GEMINI.md` auto-load).

The **inventory tables** below (skills · commands · agents · procedures · projects) are **auto-generated** from the filesystem by `snippets/sync_agent_stubs.py` between `<!-- BEGIN:… -->` / `<!-- END:… -->` markers. Everything *outside* the markers is hand-written prose.

## The mental model

- **`GLOBAL.md`** = the canonical cross-project contract (authority, secrets, live-state boundaries, and reporting style). Sync embeds it into each runtime's global rules.
- **`AGENTS.md`** = each repository's compact local rulebook: exact test gates and non-inferable domain invariants.
- **`CLAUDE.md`** / **`GEMINI.md`** = thin `@./AGENTS.md` wrappers.
- **`procedures/`** = canonical markdown workflows compiled into runtime skills. If native skill discovery is unavailable, [procedure routing](procedures/INDEX.md) selects the workflow.

## Skills — say the trigger, the agent does the thing

<!-- BEGIN:skills -->
**5 shared skills** — say the trigger, the agent runs the procedure.

| Skill | What it does |
|---|---|
| **agent-operations** | Dispatch bounded workers, run /arena or /swarm, coordinate shared checkouts or quotas, summarize via /ketchup, or run blind independent review. |
| **cleanup** | Clean up session-owned disposable files, worktrees, processes, and redundant storage while keeping what is needed for reconstruction. |
| **llm-ops** | Govern application LLM calls (single entry point, fleet routing, schemas, ledgers, evals), cheapest-at-parity model selection, pricing, and /refresh-… |
| **machine-operations** | Resolve Mac credential sources (OpenRouter, Linear, Gemini), HTTP secret redaction, or live-host authority before cross-machine work. |
| **socratic-tutor** | Structured Socratic tutoring when the user explicitly asks to be taught, quizzed, or drilled to mastery on a topic: diagnostic placement, a skill map… |
<!-- END:skills -->

## Commands — type these

<!-- BEGIN:commands -->
**0 commands** — type these.

| Command | What it does |
|---|---|
<!-- END:commands -->

## What happens automatically (no action needed)

- **On `git commit`** → `githooks/pre-commit` blocks credential files and suspected hardcoded secrets without printing their values, composing any local `.githooks/pre-commit`.
- **On `git push`** → `githooks/pre-push` runs any local `.githooks/pre-push`; inside `agent-instructions`, it also runs the public-boundary check, generated-artifact check, and `pytest snippets`.
- Hooks live in `githooks/` and are wired per-repo via `core.hooksPath` by `snippets/sync_agent_stubs.py`.

## Audit agents

<!-- BEGIN:agents -->
No generated audit agents. Use the runtime's general-purpose worker through `agent-operations`.
<!-- END:agents -->

## Procedures — the tool-neutral export

<!-- BEGIN:procedures -->
**9 files** in `procedures/` — the **canonical, tool-neutral source**. `sync_agent_stubs.py` generates 5 shared Claude, Codex, and Antigravity skills FROM these, so every runtime reads the same markdown Claude runs:

`INDEX.md`, `agent-operations.md`, `cleanup.md`, `context-engineering.REFERENCE.md`, `context-engineering.md`, `llm-ops.REFERENCE.md`, `llm-ops.md`, `machine-operations.md`, `socratic-tutor.md`
<!-- END:procedures -->

## Projects under the rulebook

<!-- BEGIN:projects -->
**13 projects** in the discovered population. Present rulebooks layer local `AGENTS.md` on the global core:

| Project | Rulebook files present |
|---|---|
| simplify_agent_instructions | AGENTS.md, CLAUDE.md, GEMINI.md |
| agent-instructions | AGENTS.md, CLAUDE.md, GEMINI.md |
| angel-memos | AGENTS.md, CLAUDE.md, GEMINI.md |
| bhanu-resume-system | AGENTS.md, CLAUDE.md, GEMINI.md |
| blog-engine | AGENTS.md, CLAUDE.md, GEMINI.md |
| date-suggester | AGENTS.md, CLAUDE.md, GEMINI.md |
| earnings-summary | AGENTS.md, CLAUDE.md, GEMINI.md |
| huntdesk | AGENTS.md, CLAUDE.md, GEMINI.md |
| portfolio-tracker | AGENTS.md, CLAUDE.md, GEMINI.md |
| reading-companion-app | AGENTS.md, CLAUDE.md, GEMINI.md |
| repo-maintenance | AGENTS.md, CLAUDE.md, GEMINI.md |
| wealthplan | AGENTS.md, CLAUDE.md, GEMINI.md |
| xr-glasses-dev-guide | AGENTS.md, CLAUDE.md, GEMINI.md |
<!-- END:projects -->

## Adding a new project

1. Add a concise `AGENTS.md` with exact validation commands and non-inferable local boundaries.
2. Run `python3 snippets/sync_agent_stubs.py` to generate thin `CLAUDE.md`/`GEMINI.md` wrappers, wire `githooks/`, and update this map.

## Moving the source checkout

Regenerate adapters after moving this repository so generated global links resolve to its current location. Keep the checkout outside runtime configuration directories (for example, not directly inside `~/.gemini`). See [the installation notes](README.md#runtime-installation-and-relocation).
