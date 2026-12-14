# Model Cost/Performance Frontier

**Last refreshed: 2026-12-13 for Anthropic (Fable 5.2, Opus/Sonnet/Haiku 5.5), OpenAI (GPT-6.2 Astra/Sol, GPT-6 Luna, GPT-5.6 retirement), and Google Gemini 4/3.x pricing and deprecation; 2026-10-24 for OpenRouter open-weight candidates. Next review: 2027-01-12.**

Blended search sort key: `(6 * input + 1 * output) / 7` (USD/MTok, lowest prompt-length tier). OpenRouter rows reflect cheapest sampled endpoint with ≥99% 30-min uptime at verification; refresh before use. Use measured input/output splits for real cost projections.

| Model id in code | Provider | Input $/MTok | Output $/MTok | Blended $/MTok | Context | Claimed strengths | Price/spec verified | Source |
|---|---|---:|---:|---:|---:|---|---|---|
| `z-ai/glm-5.3-flash` | OpenRouter (`open-inference/fp4`) | 0.018402 | 0.1062 | 0.03 | 1,048,576 | Value candidate / general reasoning · tools | 2026-10-24 | [Endpoints](https://openrouter.ai/api/v1/models/z-ai/glm-5.3-flash/endpoints), [model card](https://huggingface.co/zai-org/GLM-5.3-Flash) |
| `openai/gpt-oss-120b` | OpenRouter (`near-ai/fp4`) | 0.03 | 0.15 | 0.05 | 131,072 | Throughput alternative / evaluate task quality | 2026-10-24 | [Endpoints](https://openrouter.ai/api/v1/models/openai/gpt-oss-120b/endpoints), [model card](https://huggingface.co/openai/gpt-oss-120b) |
| `deepseek/deepseek-v4-flash-0731` | OpenRouter (`baidu/fp8`) | 0.04444 | 0.13332 | 0.06 | 1,048,576 | Low-cost alternative / reasoning · coding | 2026-10-24 | [Endpoints](https://openrouter.ai/api/v1/models/deepseek/deepseek-v4-flash-0731/endpoints), [model card](https://huggingface.co/deepseek-ai/DeepSeek-V4-Flash-0731) |
| `deepseek/deepseek-v4.1-flash-1017` | OpenRouter (`sail-research/fp4/us`) | 0.101 | 0.15 | 0.11 | 1,048,576 | Recent checkpoint / reasoning · coding | 2026-10-24 | [Endpoints](https://openrouter.ai/api/v1/models/deepseek/deepseek-v4.1-flash-1017/endpoints), [model card](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017) |
| `xiaomi/mimo-v2.6-flash` | OpenRouter (`io-net/fp8`) | 0.1 | 0.28 | 0.13 | 1,048,320 | Efficient candidate / extraction · tool tasks | 2026-10-24 | [Endpoints](https://openrouter.ai/api/v1/models/xiaomi/mimo-v2.6-flash/endpoints), [model card](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Flash-RL) |
| `gpt-6-luna` | OpenAI | 0.10 | 0.50 | 0.16 | 1.05M | Efficient candidate / focused high-volume tasks | 2026-12-13 | [Luna specs](https://developers.openai.com/api/docs/models/gpt-6-luna) |
| `claude-haiku-5-5` | Anthropic | 0.10 | 0.50 | 0.16 | 1M | Low-latency / classify · extract · route (≤100K price) | 2026-12-13 | [Haiku specs](https://platform.claude.com/docs/en/models/haiku-5-5/overview) |
| `z-ai/glm-5.3` | OpenRouter (`wafer/us`) | 0.079 | 1.4 | 0.27 | 1,048,576 | Stronger reasoning candidate / FP4 endpoint | 2026-10-24 | [Endpoints](https://openrouter.ai/api/v1/models/z-ai/glm-5.3/endpoints), [model card](https://huggingface.co/zai-org/GLM-5.3) |
| `xiaomi/mimo-v2.6-pro` | OpenRouter (`deepinfra/fp8`) | 0.387 | 0.783 | 0.44 | 1,048,576 | Higher-capability open-weight candidate | 2026-10-24 | [Endpoints](https://openrouter.ai/api/v1/models/xiaomi/mimo-v2.6-pro/endpoints), [model card](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Pro-RL) |
| `gemini-3.5-flash-lite` | Google | 0.30 | 2.50 | 0.61 | 1M | Cheapest active Google / classify · structured extract | 2026-12-13 | [Pricing](https://ai.google.dev/gemini-api/docs/pricing) |
| `moonshotai/kimi-k3` | OpenRouter (`relace/fp4`) | 0.19 | 8.94 | 1.44 | 1,048,576 | Coding alternative / output-heavy cost | 2026-10-24 | [Endpoints](https://openrouter.ai/api/v1/models/moonshotai/kimi-k3/endpoints), [model card](https://huggingface.co/moonshotai/Kimi-K3) |
| `gemini-4-hydrogen` | Google | 1.50 | 7.50 | 2.36 | 1,048,576 shared | Daily driver / fast coding · agentic · multimodal | 2026-12-13 | [Hydrogen specs](https://ai.google.dev/gemini-api/docs/models/gemini-4-hydrogen) |
| `claude-sonnet-5-5` | Anthropic | 2.00 | 10.00 | 3.14 | 1M | Workhorse / implementation · multistep tool use | 2026-12-13 | [Sonnet specs](https://platform.claude.com/docs/en/models/sonnet-5-5/overview) |
| `gpt-6.1-sol` | OpenAI | 2.00 | 10.00 | 3.14 | 1.05M | Complex coding · computer use | 2026-12-13 | [Sol specs](https://developers.openai.com/api/docs/models/gpt-6.1-sol) |
| `gpt-6.2-sol` | OpenAI | 2.00 | 10.00 | 3.14 | 1.05M | Current Sol workhorse / coding · agents; cached input `$0.10/MTok` | 2026-12-13 | [GPT-6.2 specs](https://developers.openai.com/api/docs/models/gpt-6.2) |
| `gemini-4-neon` | Google | 3.00 | 15.00 | 4.71 | 1,048,576 shared | Frontier balance / SWE · knowledge; paid tier only | 2026-12-13 | [Neon specs](https://ai.google.dev/gemini-api/docs/models/gemini-4-neon) |
| `gemini-4-argon` | Google | 4.00 | 20.00 | 6.29 | 1,048,576 shared | Efficient Gemini 4 reasoning · agents; paid tier only | 2026-12-13 | [Argon specs](https://ai.google.dev/gemini-api/docs/models/gemini-4-argon) |
| `gemini-4-carbon` | Google | 4.00 | 20.00 | 6.29 | 1,048,576 shared | Max reasoning depth / architecture · debugging | 2026-12-13 | [Carbon specs](https://ai.google.dev/gemini-api/docs/models/gemini-4-carbon) |
| `claude-opus-5-5` | Anthropic | 4.00 | 20.00 | 6.29 | 1M | Long-running coding · knowledge work | 2026-12-13 | [Opus specs](https://platform.claude.com/docs/en/models/opus-5-5/overview) |
| `claude-fable-5-2` | Anthropic | 8.00 | 40.00 | 12.57 | 1M | Current frontier orchestrator / adaptive thinking always on; 20% below Fable 5.1 | 2026-12-13 | [Fable 5.2 specs](https://platform.claude.com/docs/en/models/fable-5-2/overview) |
| `gpt-6.2-astra` | OpenAI | 8.00 | 40.00 | 12.57 | 1.05M | Current frontier orchestrator / hardest reasoning · coding; cached input `$0.40/MTok` | 2026-12-13 | [GPT-6.2 specs](https://developers.openai.com/api/docs/models/gpt-6.2) |
| `claude-fable-5-1` | Anthropic | 10.00 | 50.00 | 15.71 | 1M | Prior frontier orchestrator / superseded by Fable 5.2 | 2026-12-13 | [Fable 5.1 specs](https://platform.claude.com/docs/en/models/fable-5-1/overview) |
| `gpt-6-astra` | OpenAI | 10.00 | 50.00 | 15.71 | 1.05M | Prior frontier orchestrator / superseded by GPT-6.2 Astra | 2026-12-13 | [Astra specs](https://developers.openai.com/api/docs/models/gpt-6-astra) |

## Active pricing cliffs and tier gotchas

- **Gemini 4 (`hydrogen`, `neon`, `argon`, `carbon`):** 1,048,576 shared input+thinking+output window; output price includes thinking; implicit caching runs automatically on prompts ≥4,096 tokens (95% discount, `$0.15/MTok` on Neon; explicit `cachedContents` unsupported); Batch/Flex is 0.5×, Priority is 1.8×. Retired `gemini-2.5-*`, `gemini-3.5-flash`, and `gemini-3.7-flash` auto-route; `gemini-3.1-flash-tts-preview` shuts down 2026-12-18.
<!-- cliff: 2027-01-01 gemini-3.8-flash and gemini-3.6-flash intro pricing ends ($0.75/$3.75 -> $1.50/$7.50) -->
- **Claude (`haiku-5-5`, `sonnet-5-5`, `opus-5-5`, `fable-5-2`, `fable-5-1`):** Haiku jumps to `$0.50/$2.50` above 100K prompt tokens (including cache tokens) and uses ~30% more tokens than Haiku 4.5. Cache reads: Haiku `$0.01`/`$0.05`, Sonnet `$0.10`, Opus/Fable 5.2 `$0.20`, Fable 5.1 `$0.25`. Batch is 0.5×.
- **OpenAI (`gpt-6-luna`, `gpt-6.1-sol`, `gpt-6.2-sol`, `gpt-6.2-astra`, `gpt-6-astra`):** Above 272K input tokens, full-request input/cache doubles and output rises 1.5×. Batch/Flex is 0.5×; Fast is 2×. Retired `gpt-5.6-luna`, `gpt-5.6-terra`, and `gpt-5.6-sol` shut down 2026-12-23 on ChatGPT/Codex.
- **OpenRouter:** Credit-purchase fee adds 5.5% (Standard) or 8% (Business) on top of listed inference quotes. Open-weight Pareto screening leaders: `z-ai/glm-5.3-flash` → `z-ai/glm-5.3` → `xiaomi/mimo-v2.6-pro` (and `moonshotai/kimi-k3` for coding).
