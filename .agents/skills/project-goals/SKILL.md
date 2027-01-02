---
name: project-goals
description: How success is measured for agent-instructions overall and per subsystem, naming owning commands/files (without copying thresholds), top unmeasured gaps, and explicit non-goals. Use before scoping work or ranking a backlog.
---

# Project goals (`agent-instructions`)

**North Star:** Maintain a minimal, cross-runtime, evidence-backed agent contract, safety hook layer, and stdlib-only `fleetllm` package so every repository gets safe defaults with minimal context tax.

Passing unit tests proves sync and schema behavior, not that instructions improve live agent decisions. Never store score snapshots or copied thresholds here—read the owning command or file.

## Measured Today

| Subsystem | Success | Command & owning bar |
|---|---|---|
| Public boundary & secrets | Zero private state, paths, or credentials tracked or pushed | `python3 snippets/check_public_boundary.py`, `githooks/pre-commit`, `bash scripts/audit_public_refs.sh` |
| Context budget | Global contract, repo `AGENTS.md`, and skill listing stay inside caps | `pytest snippets/test_global_layer_budget.py` |
| Adapter sync & link closure | Canonical procedures generate lossless adapters with valid links across runtimes | `python3 snippets/sync_agent_stubs.py --check --artifacts-only`, `pytest snippets/test_sync_agent_stubs.py snippets/test_guide_generation.py` |
| `fleetllm` package | Stdlib-only wheel builds cleanly and passes strict types, lint, and tests | `.github/workflows/fleetllm.yml` (`packages/fleetllm`: `pytest`, `pyright`, `ruff`, wheel smoke test) |
| Model frontier freshness | Active model prices, cliffs, and API gotchas are not expired | `python3 snippets/sync_agent_stubs.py --check --require-current-frontier` (`procedures/llm-ops.REFERENCE.md`) |
| Single-turn outcome regression (advisory) | Authority, scope, and delegation wording preserves expected decisions | `python3 snippets/interaction_outcome_eval.py` (`evals/agent_system/interaction_outcome_cases.jsonl`, `storage_lifecycle_cases.jsonl`) |
| End-to-end instruction value | Global layer additions earn their context tax against the prune rule | `evals/agent_system/global_layer_ablation.md` |

## Top Unmeasured Gaps
1. **Live multi-turn tool-execution compliance:** `snippets/interaction_outcome_eval.py` tests single-turn prose only, not real tool-calling trajectories.
2. **Judge qualification:** `config/judge_route.json` has `qualification_receipt: null`, so automated judge scores are advisory only.
3. **Real-world skill invocation accuracy:** no live telemetry measures how often skills trigger accurately or get missed across runtimes.
4. **Fleet-wide sibling `AGENTS.md` drift:** no single offline command reports sibling `AGENTS.md` byte sizes or stale links across all repos.

## Explicit Non-Goals
- Private host registries, credentials, launchd plists, or raw eval receipts in Git (live in ignored `.private-state/`)
- Non-stdlib dependencies or HTTP/SDK clients inside `packages/fleetllm`
- Recoverable codebase tours in `GLOBAL.md` or `AGENTS.md`
- Unmeasured global-layer growth or raising budget caps without ablation evidence
- Owning single-project operational scripts that belong in a sibling repository
