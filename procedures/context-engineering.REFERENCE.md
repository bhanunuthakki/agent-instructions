# Active model gotchas and prose hygiene

Active API and prompting constraints only (rechecked 2026-12-25). Re-verify on major model updates. Pricing, cliffs, and retirements live in [llm-ops.REFERENCE.md](llm-ops.REFERENCE.md).

## Active model families

- **Google Gemini 4 (`neon`, `hydrogen`, `carbon`):** Unified 1,048,576-token window (input + thinking + output); 65,536 synchronous output cap (`background=True` for longer decode). `neon`/`hydrogen` default `thinking_level="high"` (`low`/`medium`/`high`/`xhigh`); `carbon` defaults `medium` and caps at `high`; `minimal` returns an error. Lower `thinking_level` rather than shrinking `max_output_tokens`. Omit `temperature`/`top_p`/`top_k` (out-of-range returns `400`). Explicit `cachedContents` is unsupported; implicit caching runs automatically on prompts ≥4,096 tokens (keep static context first, dynamic input last). Never prompt raw-text JSON tool calls with zero declared tools (`MALFORMED_FUNCTION_CALL`).
- **Anthropic Claude (`fable-5-2`, `opus-5-6`, `sonnet-5-6`, `opus-5-5`, `sonnet-5-5`, `haiku-5-5`):** 1M context (128K max output on `opus-5-6` and `sonnet-5-6`). `fable-5-2` (default high effort—dial effort down on lighter tasks; keep system prompt and tool definitions stable mid-conversation), `opus-5-6`, `sonnet-5-6` (default `medium` effort; rejects legacy `between_tools`/disabled thinking with `400`), and `opus-5-5` keep adaptive thinking always on (`output_config.effort`). Remove repeated generic verification prompts (triggers wasteful over-verification); keep explicit completion criteria and repository gates.
- **OpenAI (`gpt-6.2-astra`, `gpt-6.2-sol`, `gpt-6-luna`):** 1.05M context. On `gpt-6.2` and later, Responses API drops cached reasoning items on mid-conversation prefix or model edits and appends top-level `instructions` after `input` at the uncached input rate—put reusable cached instructions in the first `developer` message inside `input`.

## Authored prose hygiene (`unslop`)

- Pick one Diátaxis mode per doc/section (Tutorial, How-to, Reference, or Explanation).
- Use exact codebase symbols, flags, paths, and commands instead of synonyms.
- State each load-bearing fact once; link to the owning source instead of repeating counts, limits, or rules across sections.
- Cut AI-slop filler: `-ing` participial tails (*"ensuring..."*, *"highlighting..."*), vague attributions (*"experts say"*), filler verbs (*"delve"*, *"crucial"*, *"pivotal"*, *"serves as"*, *"tapestry"*), and forced groups of three.
