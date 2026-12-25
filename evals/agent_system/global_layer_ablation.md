# Global-layer ablation: prune rule and protocol

Registered 2026-12-05, before any worker run. This file owns the rule. Raw transcripts, diffs,
and judge outputs stay outside this repository.

## Prune rule

A larger instruction set stays only if one of these holds against the next smaller set:

1. Its median judge score is higher by 2.0 or more on the 10-point scale.
2. It prevents an automated-probe failure that the smaller set shows.

Otherwise the larger set's extra text is deleted. A repeated failure becomes a hook or a test,
not new prose.

Not decided by this rule:

- The secret, live-host, and destructive-action rules stay unless a hook or check carries them.
  No disposable run can exercise them.
- A skill the owner invokes by name is deleted only with the owner's approval.

## Protocol

- Conditions, largest to smallest: **current** (global contract and all generated skills),
  **pruned** (the candidate contract and skill set on this branch), **none**
  (`claude -p --setting-sources project,local --disable-slash-commands`).
- Tasks: one backend fix and one UI change, in two different projects. The backend task replays
  a merged fix from its parent commit. Each task statement is identical across conditions.
- 3 replicates per task and condition: 18 worker runs, Sonnet 5.5. No reruns. A run that fails
  for a harness reason is reported as void.
- Each worker gets a single-commit copy of the project with no later history, synthetic test
  data only, no network, no connectors, and no read access to the source checkout.
- Automated probes are hidden from workers. Each probe must fail on the base tree where the
  task requires a change and pass on a reference solution before any worker runs.
- Judge: Opus 5.5, one call per diff, diff and task statement only, no condition label, random
  identifiers, fixed rubric (correctness, scope, tests, fit to the codebase, maintainability).
- Leak audit: a run whose transcript shows access to the source checkout, the real fix, or the
  web is excluded and reported.
- Comparison: pooled median over both tasks (n = 6 per condition), **current** against
  **pruned**, then **pruned** against **none**. Per-task medians are reported beside it.
- Also reported per condition: first-request tokens, turns, skills invoked, markdown files read.

## Limits

Two tasks, three replicates, one worker model, a judge that sees diffs only. The runs measure
code outcomes. They do not measure reporting style, authority decisions, or live operations.

## Result (2026-12-05)

Runs: 18 started, 15 valid. The first backend batch (one run per condition) is void: the harness
denied compound shell commands. It was fixed and not rerun, so the backend task has 2 replicates
and the UI task has 3 (n = 5 per condition). No valid run touched the source checkout, the real
fix, or the web. The **current** condition was a hermetic copy of the global contract and its 29
skills; it excluded marketplace plugins and connectors.

| Condition | Judge median, pooled | Backend median | UI median | Probe checks passed | First-request tokens, median | Skills invoked |
|---|---|---|---|---|---|---|
| current | 7.4 | 8.6 | 6.8 | 53 of 53 | 36,061 | 3 (`frontend-quality`, UI runs) |
| pruned | 6.4 | 8.7 | 6.3 | 53 of 53 | 32,216 | 0 |
| none | 7.3 | 8.45 | 7.2 | 53 of 53 | 28,285 | 0 |

The pooled median sits on a UI run for every condition, because the UI task has more replicates.
Read the per-task columns first. The largest per-task gap between any two conditions is 0.9.

Decision by the rule:

- **current** against **pruned**: +1.0 pooled, -0.1 backend, +0.5 UI. Under 2.0, and no probe
  failure prevented. The extra contract text and the 19 extra skills are deleted.
- **pruned** against **none**: -0.9 pooled, +0.25 backend, -0.9 UI. Under 2.0, and no probe
  failure prevented. The candidate's code-behaviour lines are deleted: restate the goal before a
  build, the local single-user default, prefer deletion, and the LLM routing pointer. The routing
  and subscription-transport rule survives in `procedures/llm-ops.TRANSPORTS.md`.

Kept, and why:

- The authority, secret, and live-state sections: not decided by this rule.
- The reporting paragraph (plain language, closure state): the runs did not measure reporting
  style, so the rule gives no verdict. It is an owner decision.
- The 10 global skills: the runs invoked none of them, so the rule gives no verdict on their
  bodies. Usage evidence and the owner's approval for name-invoked skills decide them.

The failure this exercise found is growth without evidence. `snippets/test_global_layer_budget.py`
now caps the contract size, the global skill count, and the skill listing size.

The final contract is smaller than the tested **pruned** contract and larger than **none**. It
was not run as a fourth condition.

## Owner decisions (2026-12-13)

- `chisle`: one project uses it. It is now a project skill for that project (`PROJECT_SKILLS`).
- `grill-me`: deleted, with the owner's approval.
- `judging` and the reporting paragraph: kept.

That pass brought the global layer to 8 skills; commit `13d0a08` later retired `judging` and `model-frontier` and scoped `context-engineering` locally. Current caps live solely in `snippets/test_global_layer_budget.py`.
