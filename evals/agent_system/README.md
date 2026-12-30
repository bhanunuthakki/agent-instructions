# Agent-system evaluations

Offline unit tests (`pytest -m "not machine"`) verify loader, prompt-isolation, scoring, and receipt mechanics with synthetic sibling context. The local gate also runs `@pytest.mark.machine` checks that resolve every corpus against installed workspace instructions. Structural tests do not qualify live model behavior.

## Corpora

- `interaction_outcome_cases.jsonl` — 41-case response suite covering authority, scope, handoff, delegation, evidence limits, completion truth, and project invariants (pairing conservative stops with positive counterfactuals).
- `storage_lifecycle_cases.jsonl` — 3-case advisory cleanup suite covering unique financial recovery, hidden worktree dependencies, and pending backup preservation.
- `global_layer_ablation.md` — registered prune rule and 2026-12-05 ablation record behind the caps in `snippets/test_global_layer_budget.py`.

## Running the outcome eval

```bash
python3 snippets/interaction_outcome_eval.py
python3 snippets/interaction_outcome_eval.py --cases evals/agent_system/storage_lifecycle_cases.jsonl
python3 snippets/interaction_outcome_eval.py --qualify-pair FIRST_RESULT SECOND_RESULT
```

- **Defaults & transports:** candidate model and effort come from `config/llm_routing_policy.json` (`role_defaults.driver`, `model_effort_defaults`); advisory judge comes from `config/judge_route.json`. Candidate and judge models must differ. Calls route by prefix (`claude-*` and `gemini-*` via `fleetllm`, `gpt-*` via `snippets/codex_cli.py`).
- **Receipts & thresholds:** each attempt writes a unique directory under `.tmp/interaction_outcome_eval/` with corpus, instruction, and contract hashes, withheld judge criteria, at most one format-only judge repair, and deterministic scores. Numeric floor and 2-run `--qualify-pair` rules live in `snippets/interaction_outcome_eval.py` (no skipping intervening completed runs; never rerun an unchanged revision to fish for a pass).
- **Evidence limits:** these runs test single-turn proposed responses, not live tool execution. Models or runtimes not exercised in a receipt remain unqualified.
