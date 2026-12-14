# Procedure routing

Use this catalog when native skill discovery is unavailable. `GLOBAL.md` owns authority, secrets, and live-state rules. Ordinary coding, research, and answers need no procedure.

| Request or boundary | Procedure |
|---|---|
| OpenRouter, Linear, a credential source, HTTP secret redaction, or cross-machine/live-host work | [machine-operations](machine-operations.md), before execution |
| `/cleanup`, an end-of-session cleanup, or storage and worktree retention | [cleanup](cleanup.md) |
| Dispatch workers, `/arena`, `/swarm`, `/show-me-your-work`, `/ketchup`, shared quotas, or independent review | [agent-operations](agent-operations.md) |
| Application LLM calls, routing, schemas, evals, model selection/pricing, or `/refresh-frontier` | [llm-ops](llm-ops.md) |
| Tutoring, quizzing, or drilling to mastery (`teach me`, `tutor me`, `quiz me`, `drill me`, `help me master`) | [socratic-tutor](socratic-tutor.md) |
| Audit or rewrite `AGENTS.md`, skills, prompts, or memory (`/correct`, `/reflect`; repo-local skill in `agent-instructions`) | [context-engineering](context-engineering.md) |
