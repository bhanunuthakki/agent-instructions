# Model Cost/Performance Frontier

**Last refreshed: 2026-12-25 for Anthropic Opus/Sonnet 5.6 and Google Gemini 4 Carbon. Verified 2026-12-13: Anthropic Fable 5.2 and Haiku 5.5, OpenAI GPT-6.2/Luna, Gemini 4 Hydrogen/Neon, and `gemini-3.5-flash-lite`. OpenRouter open-weight endpoints require live `/refresh-frontier` lookup before use. Next review: 2027-01-24.**

Blended search sort key: `(6 * input + 1 * output) / 7` (USD/MTok, lowest prompt-length tier). Use measured input/output splits for real cost projections.

| Model id in code | Provider | Input $/MTok | Output $/MTok | Blended $/MTok | Context | Claimed strengths | Price/spec verified | Source |
|---|---|---:|---:|---:|---:|---|---|---|
| `gpt-6-luna` | OpenAI | 0.10 | 0.50 | 0.16 | 1.05M | Efficient candidate / focused high-volume tasks | 2026-12-13 | [Luna specs](https://developers.openai.com/api/docs/models/gpt-6-luna) |
| `claude-haiku-5-5` | Anthropic | 0.10 | 0.50 | 0.16 | 1M | Low-latency / classify · extract · route (≤100K price) | 2026-12-13 | [Haiku specs](https://platform.claude.com/docs/en/models/haiku-5-5/overview) |
| `gemini-3.5-flash-lite` | Google | 0.30 | 2.50 | 0.61 | 1M | Cheapest active Google / classify · structured extract | 2026-12-13 | [Pricing](https://ai.google.dev/gemini-api/docs/pricing) |
| `gemini-4-hydrogen` | Google | 1.50 | 7.50 | 2.36 | 1,048,576 shared | Daily driver / fast coding · agentic · multimodal | 2026-12-13 | [Hydrogen specs](https://ai.google.dev/gemini-api/docs/models/gemini-4-hydrogen) |
| `claude-sonnet-5-6` | Anthropic | 2.00 | 10.00 | 3.14 | 1M | Current Sonnet workhorse / agentic coding · adaptive thinking (`medium` default) | 2026-12-25 | [Sonnet 5.6 specs](https://platform.claude.com/docs/en/models/sonnet-5-6/overview) |
| `gpt-6.2-sol` | OpenAI | 2.00 | 10.00 | 3.14 | 1.05M | Current Sol workhorse / coding · agents; cached input `$0.10/MTok` | 2026-12-13 | [GPT-6.2 specs](https://developers.openai.com/api/docs/models/gpt-6.2) |
| `gemini-4-neon` | Google | 3.00 | 15.00 | 4.71 | 1,048,576 shared | Frontier balance / SWE · knowledge; paid tier only | 2026-12-13 | [Neon specs](https://ai.google.dev/gemini-api/docs/models/gemini-4-neon) |
| `gemini-4-carbon` | Google | 4.00 | 20.00 | 6.29 | 1,048,576 shared | Max reasoning depth / architecture · debugging | 2026-12-25 | [Carbon specs](https://ai.google.dev/gemini-api/docs/models/gemini-4-carbon) |
| `claude-opus-5-6` | Anthropic | 4.00 | 20.00 | 6.29 | 1M | Current Opus flagship / agentic coding · systems · vision (128K max output) | 2026-12-25 | [Opus 5.6 specs](https://platform.claude.com/docs/en/models/opus-5-6/overview) |
| `claude-fable-5-2` | Anthropic | 8.00 | 40.00 | 12.57 | 1M | Current frontier orchestrator / adaptive thinking always on | 2026-12-13 | [Fable 5.2 specs](https://platform.claude.com/docs/en/models/fable-5-2/overview) |
| `gpt-6.2-astra` | OpenAI | 8.00 | 40.00 | 12.57 | 1.05M | Current frontier orchestrator / hardest reasoning · coding; cached input `$0.40/MTok` | 2026-12-13 | [GPT-6.2 specs](https://developers.openai.com/api/docs/models/gpt-6.2) |

## Active pricing cliffs and tier gotchas

- **Gemini 4 (`hydrogen`, `neon`, `carbon`):** 1,048,576 shared input+thinking+output window; output price includes thinking; implicit caching runs automatically on prompts ≥4,096 tokens (95% discount, `$0.15/MTok` on Neon; explicit `cachedContents` unsupported); Batch/Flex is 0.5×, Priority is 1.8×. `gemini-4-argon` was removed from AI Studio on 2026-12-15 and auto-routes to `gemini-4-carbon`. Retired `gemini-2.5-*`, `gemini-3.5-flash`, and `gemini-3.7-flash` auto-route; legacy `gemini-3.1-flash-tts-preview` is succeeded by `gemini-3.8-flash-tts` / `gemini-3.8-flash-lite-tts`.
- **Claude (`haiku-5-5`, `sonnet-5-6`, `opus-5-6`, `fable-5-2`):** Haiku jumps to `$0.50/$2.50` above 100K prompt tokens (including cache tokens) and uses ~30% more tokens than Haiku 4.5. Cache reads: Haiku `$0.01`/`$0.05`, Sonnet `$0.10`, Opus/Fable 5.2 `$0.20`. Batch is 0.5×; Opus 5.6 Fast mode is `$8/$40` (cannot combine with Batch).
- **OpenAI (`gpt-6-luna`, `gpt-6.2-sol`, `gpt-6.2-astra`):** Above 272K input tokens, full-request input/cache doubles and output rises 1.5×. Batch/Flex is 0.5×; Fast is 2×. `gpt-5.6` Sol and Terra retired on ChatGPT/Codex on 2026-12-23; use `gpt-6-luna` or `gpt-6.2-sol`.
- **OpenRouter:** Credit-purchase fee adds 5.5% (Standard) or 8% (Business) on top of listed inference quotes. Query live endpoints API with ≥99% 30-min uptime filter before selecting open-weight models (`llm-ops.md`).

## Active model API gotchas

- **Google Gemini 4 (`neon`, `hydrogen`, `carbon`):** 65,536 synchronous output cap (`background=True` for longer decode). `neon`/`hydrogen` default `thinking_level="high"` (`low`/`medium`/`high`/`xhigh`); `carbon` defaults `medium` and caps at `high`; `minimal` errors. Lower `thinking_level` rather than shrinking `max_output_tokens`. Omit `temperature`/`top_p`/`top_k` (out-of-range returns `400`). Explicit `cachedContents` is unsupported; put static context first for implicit caching (≥4,096 tokens). Never prompt raw-text JSON tool calls with zero declared tools (`MALFORMED_FUNCTION_CALL`).
- **Anthropic Claude (`fable-5-2`, `opus-5-6`, `sonnet-5-6`):** Adaptive thinking stays on (`output_config.effort`; `sonnet-5-6` defaults `medium` and rejects legacy `between_tools`/disabled thinking with `400`; dial `fable-5-2` effort down on lighter tasks and keep system prompt/tools stable mid-conversation). Remove repeated generic verification prompts (triggers wasteful over-verification); keep explicit completion criteria and repo gates.
- **OpenAI (`gpt-6.2-astra`, `gpt-6.2-sol`, `gpt-6-luna`):** On `gpt-6.2+`, Responses API drops cached reasoning items on mid-conversation prefix or model edits and bills top-level `instructions` at uncached input rate—put reusable cached instructions in the first `developer` message inside `input`.
