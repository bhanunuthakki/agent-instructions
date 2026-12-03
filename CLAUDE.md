# Claude Code

@AGENTS.md

Claude-specific mechanics:

- Generated Claude skills and commands are adapters over tracked canonical procedures; edit the source and synchronize it.
- Use the Agent tool for bounded delegation selected through `agent-operations`.
- Cross-service subagents and Gemini routing: Antigravity can be called non-interactively via CLI (`agy -p`, e.g., `--model`, `--effort`, `--output-format json`, `--json-schema`, `--sandbox`) as a subagent from Claude Code. Prefer subscription-backed `agy -p` over metered AI Studio / Gemini Developer API (`GEMINI_API_KEY`), matching `claude -p` (`snippets/claude_cli.py`) over the metered Claude API (`ANTHROPIC_API_KEY`).
