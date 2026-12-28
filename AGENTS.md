# Agent-instructions — project rulebook

This repository owns the shared contract, canonical procedures, runtime adapters, and shared Git hooks.

## Source and state ownership

- `GLOBAL.md` owns cross-project authority, secret, live-state, and reporting rules (capped by `snippets/test_global_layer_budget.py`). `CLAUDE.md` and `GEMINI.md` are thin `@./AGENTS.md` wrappers.
- `procedures/` owns canonical workflows. `snippets/sync_agent_stubs.py` generates global and `PROJECT_SKILLS` adapters and `AGENTS_GUIDE.md` tables, and wires `githooks/`. Edit tracked source only; never edit generated copies.
- `packages/fleetllm/` is the canonical stdlib-only package for subscription CLIs, policy, and pure eval math. Siblings still import `snippets/` compatibility wrappers (`claude_cli.py`, `llm_policy.py`), `codex_cli.py`, `linear_cli.py`, and `config/` routes; preserve their public interfaces.
- Private registries (`operations/HOSTS.md`, `operations/JOBS.md`) and raw evaluation artifacts belong in ignored `.private-state/` (`AGENT_INSTRUCTIONS_PRIVATE_STATE_ROOT`), enforced by `snippets/check_public_boundary.py`.
- `evals/agent_system/` owns routing and interaction corpora; structural tests do not prove live model behavior.

## Work and validation

- Use [context-engineering](procedures/context-engineering.md) for instruction changes and record where removed safety or authority rules survive. Do not rewrite historical worktrees en masse.
- Regenerate adapters with `python3 snippets/sync_agent_stubs.py --artifacts-only` (and `snippets.sync_agent_stubs.materialize_guide(False)` when the inventory changes). It also takes `--check` and `--dry-run`, not `--help`.
- Before committing or pushing, run `BHANU_DEVELOPER_ROOT=/Applications PYTHON_BIN=<verified-python> sh githooks/pre-push` and `git diff --check`. The hook and offline CI (`-m "not machine"`) validate both `snippets` and `packages/fleetllm`; missing `pytest` is unavailable evidence.
