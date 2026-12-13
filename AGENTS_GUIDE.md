# Your agent system — human guide

A one-page map of what you have and when it fires. **This file is for you, not the agents** — no tool loads it into context (only `AGENTS.md`/`CLAUDE.md`/`GEMINI.md` auto-load).

The **inventory tables** below (skills · commands · agents · procedures · projects) are **auto-generated** from the filesystem by `snippets/sync_agent_stubs.py` and live between `<!-- BEGIN:… -->` / `<!-- END:… -->` markers — so the counts can never silently drift again. The pre-push hook runs `--check` and fails if they fall out of date. Everything *outside* the markers is hand-written prose; edit it freely.

## The mental model

- **`GLOBAL.md`** = the canonical cross-project contract. Sync embeds it in each runtime’s global rules; its shared references point back to this checkout.
- **`AGENTS.md`** = each repository’s local charter: purpose, improvement priorities, authorities, boundaries, and validation. The instruction repository has its own local charter too.
- **`CLAUDE.md`** / **`GEMINI.md`** = local wrappers that import the local `AGENTS.md` once and add runtime mechanics. Global generation strips the local import, so this repository’s instructions do not leak into other projects.
- **`procedures/`** = the heavy "how-to" guides (auth, deploy, evals…), as plain markdown any tool can read. **The canonical source** — the runtime skills and commands are generated *from* these.
- **Skills / commands / hooks** = runtime adapters and deterministic checks. If native skill discovery is unavailable, [the procedure catalog](procedures/INDEX.md) identifies the relevant canonical workflow. [Machine operations](procedures/machine-operations.md) owns Mac credentials and host-sensitive operations; agents load it when that work is requested.

You rarely touch any of this. It just shapes how the agent behaves.

## Evidence governance

Ordinary personal work uses direct evidence and the applicable repository checks. The formal machinery below applies to an explicitly governed review or a named consequential release gate; routine code, configuration, and local deployment do not enroll a statistical audit fleet.

- **Shared language:** root `DEFINITIONS.md` defines only cross-project control-plane terms. Projects may add terms but never override them.
- **Review rigor:** J0 is deterministic; J1 uses one Judge; J2 uses one specialist plus a conditional independent second Judge; J3 is reserved for actual irreversible or external actions and requires owner approval only to PASS.
- **Reliability loop:** an exclusive writer seals task identity before work and typed receipts separate routing from execution. Mandatory J3/exception controls are censused; ordinary prevalence estimates use sealed episodes and owner-ratified, per-stratum Statistical Sample Targets.
- **Activation boundary:** Judge purposes, ordinary sampling, evidence authenticity, and invocation coverage remain shadow-only until calibration, tolerances/confidence, verifier-backed evidence, and an independent Task Population Frame are ratified. Receipt audits cannot detect omitted work by themselves.
- **Adaptation:** the ledger may recommend promotion or demotion, but changes require owner ratification. Missing statistical targets or sample volume reports `INSUFFICIENT_EVIDENCE`; budget never manufactures confidence.

## Skills — say the trigger, the agent does the thing

<!-- BEGIN:skills -->
**10 shared skills** — say the trigger, the agent runs the procedure.

| Skill | What it does |
|---|---|
| **agent-operations** | Dispatch bounded workers or coordinate shared worktrees, resources, capability roles, /arena bakeoffs, /swarm fan-out, /show-me-your-work trails, and… |
| **chisle** | Apply the requested persistent efficiency modifier to a code chat. |
| **cleanup** | Clean up session resources and redundant history, retaining only what is needed for reconstruction. |
| **context-engineering** | Audit or rewrite AGENTS.md, CLAUDE.md, GEMINI.md, prompts, skills, tool schemas, or memory placement. |
| **grill-me** | Resolve load-bearing product unknowns before building or deciding, or deepen a prompt via /sharpen. |
| **judging** | Govern explicit Judge, Critic, evaluation-suite, or consequential incomplete-oracle review work through proportional evidence tiers, independence rul… |
| **llm-ops** | Govern application LLM calls via one entry point, purpose-based routing, schema validation, attributable fallbacks, cost/latency logging, and represe… |
| **machine-operations** | Resolve this machine's approved credential source and client before OpenRouter or Linear operations, or the live host authority before cross-machine… |
| **model-frontier** | Select a hosted or open-weight LLM/runtime against the dated cost and capability frontier, covering cost comparisons, cheapest-at-parity routing, and… |
| **socratic-tutor** | Structured Socratic tutoring when the user explicitly asks to be taught, quizzed, or drilled to mastery on a topic: diagnostic placement, a skill map… |
<!-- END:skills -->

## Commands — type these

<!-- BEGIN:commands -->
**0 commands** — type these.

| Command | What it does |
|---|---|
<!-- END:commands -->

## What happens automatically (no action needed)

- **On `git commit`** → the pre-commit hook blocks credential files and suspected hardcoded secrets without printing their values. If it flags a false positive, repair the rule with a regression test; do not bypass the safety gate.
- **On `git push`** → the effective pre-push hook runs the project gate, then verifies the global instruction system, generated artifacts, human guide, and tests. The tracked instruction repository and every wired project use the shared hook path; an optional project `.githooks/pre-push` is composed, not substituted. Resolve a failing prerequisite or check before pushing.
- Hooks live in the tracked `githooks/` directory and are wired into each repo by `snippets/sync_agent_stubs.py`. They apply across Claude, Codex, Gemini, and plain `git`.
- Live Judge ledgers and policy ratification live in the ignored private state root, not this public repository. The default is `.private-state/`; `AGENT_INSTRUCTIONS_PRIVATE_STATE_ROOT` may name another absolute location. The tracked evaluation policy is an unratified template.

## Audit agents

<!-- BEGIN:agents -->
No generated audit agents. Use the runtime's general-purpose worker through `agent-operations`.
<!-- END:agents -->

## Procedures — the tool-neutral export

<!-- BEGIN:procedures -->
**25 files** in `procedures/` — the **canonical, tool-neutral source**. `sync_agent_stubs.py` generates 10 shared Claude, Codex, and Antigravity skills FROM these, so every runtime reads the same markdown Claude runs:

`INDEX.md`, `agent-operations.ARENA.md`, `agent-operations.SCHEDULING.md`, `agent-operations.md`, `chisle.md`, `cleanup.STORAGE-REFERENCE.md`, `cleanup.STORAGE.md`, `cleanup.md`, `context-engineering.REFERENCE.md`, `context-engineering.md`, `grill-me.md`, `judging.EVALS.md`, `judging.REFERENCE.md`, `judging.md`, `llm-ops.CONTRACTS.md`, `llm-ops.EVALS.md`, `llm-ops.FLEET.md`, `llm-ops.TRANSPORTS.md`, `llm-ops.md`, `machine-operations.REDACTION.md`, `machine-operations.md`, `model-frontier.REFERENCE.md`, `model-frontier.REFRESH.md`, `model-frontier.md`, `socratic-tutor.md`
<!-- END:procedures -->

## Projects under the rulebook

<!-- BEGIN:projects -->
**12 projects** in the declared and discovered population. Present rulebooks layer local `AGENTS.md` on the global core; absent clones remain explicit:

| Project | Rulebook files present |
|---|---|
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

1. Drop an `AGENTS.md` in the repo (or ask the agent to write one).
2. If it has a rendered interface, add the standard `## Interface` block or seed one with `python snippets/project_agent_contract.py init --repo <path> --profile <profile>`, then replace every `TODO` with the project-owned contract, primitive catalog authority, executable paths, render recipe, drift gate, and safe-repair boundary. A primitive catalog may stay in the UI contract, a linked project document, or an established component catalog; never copy another project's vocabulary. Nonvisual repositories use profile `none`.
3. Run `python snippets/project_agent_contract.py check --repo <path>` and `python3 snippets/sync_agent_stubs.py` — the checker verifies local UI authority; sync adds the `CLAUDE.md`/`GEMINI.md` wrappers, wires the git hooks, re-lists the project, and reports non-blocking migration warnings for any other project without an Interface declaration.

## If you switch off Claude

The same sources remain usable: `GLOBAL.md` + the applicable local `AGENTS.md` + `procedures/INDEX.md` and selected `procedures/` are plain markdown that another capable runtime or local model can read directly. Procedures remain canonical; runtime skills are replaceable adapters. A candidate model earns blocking work through the same representative role evaluation and typed receipt rather than its provider or parameter count. The git hooks remain runtime-independent.

## Moving the source checkout

Regenerate adapters after moving this repository: global links resolve to its absolute location. Keep the checkout separate from runtime configuration directories. Legacy installations that put the source directly in `~/.gemini` must move the source first; sync detects the collision before any mutation. See [the installation notes](README.md#runtime-installation-and-relocation).
