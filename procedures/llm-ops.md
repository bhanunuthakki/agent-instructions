---
name: llm-ops
description: Govern application LLM calls (single entry point, fleet routing, schemas, ledgers, evals), cheapest-at-parity model selection, pricing, and /refresh-frontier.
---

# LLM Ops and Model Frontier

An application LLM call is complete only when its route, schema, cost, failure path, and quality can be inspected independently of model prose. Read [llm-ops.REFERENCE.md](llm-ops.REFERENCE.md) before answering model-pricing or candidate-selection questions; never pick a model from memory.

## Entry point and fleet routing

- Route every application LLM call through one typed repository entry point taking a closed `Purpose` enum, validated inputs, and an output schema—never hardcode model IDs at feature call sites.
- [`packages/fleetllm`](../packages/fleetllm) is the canonical transport and policy package (`fleetllm.claude_cli`, `fleetllm.agy_cli`, `fleetllm.policy`). `snippets/llm_policy.py` remains a compatibility shim for existing sibling imports.
- Fleet provider preference is `gemini > claude`: subscription applications default to `agy > claude` (`default_application_route: ["agy", "claude"]` in `config/llm_routing_policy.json`, with `gemini-4-neon` driver, `gemini-4-hydrogen` workhorse, `claude` fallback, and `codex` disabled). Where Factory CLI (`droid`) is installed, it serves as an optional secondary subscription fallback within the same model family (`agy > droid` for Gemini; `claude > droid` for Claude text). Resolve provider order through `fleetllm.policy` without duplicating provider tuples or adding custom routing env vars.
- Set durable per-model reasoning effort in `model_effort_defaults` (`config/llm_routing_policy.json`) and read it with `resolve_effort`; an explicit effort wins, and an unlisted model returns `None` so the CLI uses its own default.
- Membership wrappers (`fleetllm.agy_cli`, `fleetllm.claude_cli`) run answer-only in isolated temp directories and strip metered API keys and reroute env vars (`DROP_ENV` + credential suffixes) so billing never switches silently.
- OpenRouter is an opt-in last-resort metered fallback after membership failure, dispatched through one wrapper with `on_exceed = block` and per-use alerting.
- Local open-weight inference via Ollama is dormant and excluded from default fleet routes; if revived later, use the stdlib-only own-network helper [`snippets/ollama_local.py`](../snippets/ollama_local.py) (optionally bridged over a private tailnet with `tailscale serve --bg --tcp 11434 tcp://127.0.0.1:11434`).
- Explicit Judge routes stay separate (`config/judge_route.json` or project judge authority) and never inherit ordinary application fallback.

## Contracts, budgets, and telemetry

- Keep deterministic math, thresholds, state transitions, and authorization in code; use the model only for synthesis or judgment inside that envelope.
- Validate structured output with Pydantic, Zod, or an equivalent schema. Retry malformed output once with the validation error, then raise a domain error—never return `{}`, `[]`, `None`, or a guessed value.
- Enforce per-purpose budgets before dispatch; budget, auth, and config errors fail loudly without triggering operational fallback.
- Log every attempt and fallback with `purpose`, `model`, `provider`, `transport`, token counts, `public_list_cost_estimate_usd`, `elapsed_ms`, `retries`, `fallback_path`, and `safe_error_code` (store prompt/response hashes, not raw secrets or PII).

## Evals, cheapest-at-parity, and OpenRouter selection

- Before a benchmark, log, or trace supports a decision, state what it filters, truncates, or cannot show.
- Before a promotion that relies on a score comparison, run the incumbent twice on the same cases with response caching off: a gap no larger than that repeat spread is inconclusive. For high-stakes promotions, verify repeatability across multiple runs (`fleetllm.evals.stats.within_group_sd`). Skip this for Exploration.
- Calibrate eval depth to exposure: **Exploration** (typed boundary + smoke set; cannot promote a production model), **Recurring personal use** (representative corpus + failure/cost telemetry), **External, commercial** (owner-ratified thresholds + calibrated graders + release gates).
- For prose or judgment comparisons, run brand-blind dual-order pairwise evals (`A`/`B` without model labels). Promote cheaper candidates as reversible routing data only at quality parity; keep the incumbent on insufficient evidence (`<4` cases, `<10` for high stakes).
- For open-weight candidates, bind evidence to the full `runtime/model/quantization/hardware tuple` including throughput, tail latency, and amortized hardware or hosting cost.
- On OpenRouter, query current endpoints, filter to ≥99% reported 30-minute uptime, and dispatch with `provider.only`, `sort: "price"`, and `require_parameters: true`.

## `/refresh-frontier`

Re-verify only candidates under consideration against official provider model/pricing docs (or OpenRouter endpoints API + publisher model card for open-weight), update only checked rows in [llm-ops.REFERENCE.md](llm-ops.REFERENCE.md), restamp `Last refreshed` and `Next review` (≤31 days), and run `pytest snippets/test_guide_generation.py -k frontier`.
