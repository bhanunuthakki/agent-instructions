# Agent-instructions — project rulebook

This repository owns the shared contract, canonical procedures, runtime adapters, shared Git hooks, and `packages/fleetllm`.

## Source and state ownership

- `GLOBAL.md` owns cross-project authority, secret, live-state, and reporting rules (capped by `snippets/test_global_layer_budget.py`). `CLAUDE.md` and `GEMINI.md` are thin `@./AGENTS.md` wrappers.
- `procedures/` owns the 4 shared global workflows (`agent-operations`, `cleanup`, `llm-ops`, `machine-operations`). `snippets/sync_agent_stubs.py` generates runtime adapters and wires `githooks/`. Edit tracked source only; never edit generated copies.
- `packages/fleetllm/` is the canonical stdlib-only package for subscription CLIs, policy, and pure eval math.
- Private registries (`operations/HOSTS.md`, `operations/JOBS.md`) and raw evaluation artifacts belong in ignored `.private-state/` (`AGENT_INSTRUCTIONS_PRIVATE_STATE_ROOT`), enforced by `snippets/check_public_boundary.py`.
- Tradeoffs, success measures, and empirical evals: `.agents/skills/design-principles/SKILL.md`, `.agents/skills/project-goals/SKILL.md`, `.agents/skills/empirical-research/SKILL.md`.

## Validation

- Regenerate global adapters with `python3 snippets/sync_agent_stubs.py --artifacts-only` (supports `--check` and `--dry-run`, not `--help`).
- Before committing or pushing, run `BHANU_DEVELOPER_ROOT=/Applications PYTHON_BIN=<verified-python> sh githooks/pre-push` and `git diff --check`. Offline CI runs `pytest snippets -m "not machine"` and `packages/fleetllm` tests.
