# Active model gotchas and prose hygiene

Active API and prompting constraints only (rechecked 2026-12-25). Pricing, context limits, cliffs, and retirements live in [llm-ops.REFERENCE.md](llm-ops.REFERENCE.md).

## Active model API gotchas

- **Google Gemini 4 (`neon`, `hydrogen`, `carbon`):** 65,536 synchronous output cap (`background=True` for longer decode). `neon`/`hydrogen` default `thinking_level="high"` (`low`/`medium`/`high`/`xhigh`); `carbon` defaults `medium` and caps at `high`; `minimal` errors. Lower `thinking_level` rather than shrinking `max_output_tokens`. Omit `temperature`/`top_p`/`top_k` (out-of-range returns `400`). Explicit `cachedContents` is unsupported; put static context first for implicit caching (≥4,096 tokens). Never prompt raw-text JSON tool calls with zero declared tools (`MALFORMED_FUNCTION_CALL`).
- **Anthropic Claude (`fable-5-2`, `opus-5-6`, `sonnet-5-6`):** Adaptive thinking stays on (`output_config.effort`; `sonnet-5-6` defaults `medium` and rejects legacy `between_tools`/disabled thinking with `400`; dial `fable-5-2` effort down on lighter tasks and keep system prompt/tools stable mid-conversation). Remove repeated generic verification prompts (triggers wasteful over-verification); keep explicit completion criteria and repo gates.
- **OpenAI (`gpt-6.2-astra`, `gpt-6.2-sol`, `gpt-6-luna`):** On `gpt-6.2+`, Responses API drops cached reasoning items on mid-conversation prefix or model edits and bills top-level `instructions` at uncached input rate—put reusable cached instructions in the first `developer` message inside `input`.

## Authored prose hygiene (`unslop`)

- Pick one Diátaxis mode per doc/section (Tutorial, How-to, Reference, or Explanation).
- Use exact codebase symbols, flags, paths, and commands instead of synonyms.
- State each load-bearing fact once; link to the owning source instead of repeating counts, limits, or rules across sections.
- Cut AI-slop filler: `-ing` participial tails (*"ensuring..."*, *"highlighting..."*), vague attributions (*"experts say"*), filler verbs (*"delve"*, *"crucial"*, *"pivotal"*, *"serves as"*, *"tapestry"*), and forced groups of three.
