---
name: agent-operations
description: Dispatch bounded workers, run /arena or /swarm, coordinate shared checkouts or quotas, summarize via /ketchup, or run blind independent review.
---

# Agent operations

The root agent owns user intent, decomposition, synthesis, authority decisions, and final verification. Delegate only when independent parallel or isolated work saves more than setup and reconciliation (`benefit exceeds setup and reconciliation`); do not add a delegation ceremony to a serial task.

## Delegation and dispatch

- Default to one to three parallel workers at depth one. Workers do not recursively fan out by default. Never parallelize overlapping writes.
- Give each worker one outcome, the user need it serves, the prohibitions that bind it (including project rules its runtime does not load), exclusive file or worktree ownership, required evidence, and a stopping condition. Check each result against that brief before you dispatch dependent work.
- Never give a reviewer the implementer's rationale. Give an `/arena` candidate the task requirements, but never the scoring rubric.
- Before a nontrivial fan-out, ask one short user question first if the answer could materially change scope, spend, or rework (this is a cost check, not a universal receipt or another rigor tier).
- Cross-service headless delegation uses subscription CLIs through [`packages/fleetllm`](../packages/fleetllm) (`fleetllm.agy_cli`, `fleetllm.claude_cli`) and `snippets/codex_cli.py` rather than unapproved metered APIs.
- Treat unexplained checkout edits as intentional; stage explicit allowlists. Treat an auto-reconnecting browser or remote-control session as an owned mutable resource requiring verified release before handoff.
- After two equivalent failures from the same tool or mechanism, change approach or surface the blocker; never repeat an unchanged attempt.

## Independent review

For high-risk, subjective, or comparative work, spawn a fresh reviewer context with the raw diff or artifact and acceptance criteria—never leak the implementer's preferred verdict.

## Explicit modes

- **`/arena`:** run 2–3 parallel candidates in isolated worktrees on an identical prompt with the grading rubric withheld; optionally cross-judge blind (`A`/`B`/`C`), then inspect all diffs at the root and graft the best mechanisms before cleanup.
- **`/swarm`:** declare disjoint slices or race mode (`first pass` / `rank all` / `best-of`) and pin the exact commit SHA before dispatch; keep ≤3 concurrent workers unless authorized.
- **`/show-me-your-work`:** maintain a scratch append-only `decision.tsv` (`ts`, `phase`, `decision`, `why`, `evidence`, `result`) for long autonomous or multi-phase runs; remove at cleanup unless asked to commit.
- **`/ketchup`:** summarize what changed since the owner's last message in under 100 words of plain language, plus every open decision with options, risk, and recommendation.

## Shared quota and completion

- Before multi-agent bursts or recurring scheduled jobs sharing a subscription quota, inspect `.private-state/operations/JOBS.md` and the project schedule registry for protected windows and interactive reserve. In scheduled batches, defer quota-starved items and continue rather than aborting independent work.
- When delegated work finishes, cancel temporary task-owned monitors, release held resources, and verify integrated state. Preserve a user-requested persistent monitor. The root makes the final acceptance judgment and applies the global completion contract.
