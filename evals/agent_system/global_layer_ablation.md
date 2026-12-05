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
