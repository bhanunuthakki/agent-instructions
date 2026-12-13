# Procedure routing

This catalog selects a procedure when native skill discovery is unavailable. `GLOBAL.md` owns authority, secrets, and live-state rules. Read the selected body, then only the references it names for the case at hand. Ordinary coding, research, and answers need no procedure.

| Request or boundary | Procedure |
|---|---|
| OpenRouter, Linear, a credential source, or cross-machine work | [machine-operations](machine-operations.md), before execution |
| `/cleanup`, an end-of-session cleanup, or task storage and retention | [cleanup](cleanup.md) |
| Assess or rewrite instructions, skills, prompts, or memory placement (`/correct`, `/reflect`) | [context-engineering](context-engineering.md) |
| Dispatch workers, run an arena or swarm, coordinate shared resources, or schedule LLM work (`/arena`, `/swarm`, `/show-me-your-work`) | [agent-operations](agent-operations.md) |
| An application LLM purpose, prompt, schema, fallback, or budget | [llm-ops](llm-ops.md) |
| Model selection, cost comparison, or `/refresh-frontier` | [model-frontier](model-frontier.md) |
| An explicit Judge, Critic, or evaluation-suite review | [judging](judging.md) |
| An explicit interview or prompt sharpening (`/grill-me`, `/sharpen`) | [grill-me](grill-me.md) |
| The Chisle efficiency modifier, when the owner invokes it | [chisle](chisle.md) |
| Tutoring, quizzing, or drilling to mastery (`teach me`, `tutor me`, `quiz me`, `drill me`, `help me master`) | [socratic-tutor](socratic-tutor.md) |

One procedure owns the deliverable. A second procedure adds only the constraints for a boundary the work touches. Project rulebooks stay binding.
