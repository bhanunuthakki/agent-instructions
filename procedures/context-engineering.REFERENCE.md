# Context-engineering source register

Source register with access dates per entry. Anthropic, OpenAI, and Google active-generation guidance rechecked 2026-12-13 (extending 2026-11-22 / 2026-11-25 entries); older entries below retain their historical scope.

## Current model applicability — 2026-12-13 (rechecked from 2026-11-22 / 2026-11-25)

- **Anthropic (Opus 5.5, Sonnet 5.5, Fable 5.2):** Rechecked 2026-12-13 via [Prompting Claude Fable 5.2](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5-2), [Prompting Claude Opus 5.5](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5), and [Prompting Claude Sonnet 5.5](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-sonnet-5-5). **Fable 5.2** (`claude-fable-5-2`, $8/$40, 1M context, adaptive thinking always on, default high effort) supersedes Fable 5.1; dial effort down on lighter tasks, use outcome-focused prompts with explicit persistence criteria and subagent delegation boundaries, prune legacy scaffolding, and keep system prompt and tool definitions stable mid-conversation. Opus 5.5 keeps adaptive thinking always on (`output_config.effort`, default `medium`) and rejects `thinking.type: "disabled"`. Uncertainty: no local Fable 5.2 trial yet; Anthropic's historical prompt-deletion percentage does not transfer across providers or repositories without local evidence.
- **OpenAI (GPT-6.2 Astra and Sol):** Rechecked 2026-12-13 via [GPT-6.2 / latest-model guidance](https://developers.openai.com/api/docs/guides/latest-model) and [GPT-6.2 model specifications](https://developers.openai.com/api/docs/models/gpt-6.2). Confirms concise skill descriptions, lean `AGENTS.md`, matching reasoning effort (`medium`/`high`/`xhigh`), auditing heavy brevity constraints for inherently concise models, and explicit autonomy and completion boundaries. API behavior starting with GPT-6.2: Responses API drops cached reasoning items on mid-conversation prefix edits or model changes, and appends top-level `instructions` after `input` (reusable cached instructions belong in a leading `developer` message). `gpt-5.6` faces retirement on 2026-12-23 across ChatGPT and Codex surfaces. Uncertainty: GPT-6.2 behavioral parity and safe pruning on local tasks remain unmeasured.
- **Google (Gemini 4 Neon, Hydrogen, Carbon, and Argon):** Rechecked 2026-12-13 via upstream Gemini API docs (`deprecations.md`, `pricing.md`, `models/gemini-4-argon.md`, `models/gemini-4-neon.md`, `whats-new-gemini-4-neon.md`, `whats-new-gemini-3.8.md`). All four Gemini 4 models remain active with no announced shutdown date; `gemini-3.8-flash` and `gemini-3.6-flash` intro pricing ends 2026-12-31 ($0.75/$3.75 -> $1.50/$7.50 on 2027-01-01). `gemini-4-neon` (released 2026-11-18, paid tier only, $3/$15 per MTok flat) sits between `gemini-4-hydrogen` ($1.50/$7.50 daily driver) and `gemini-4-carbon` ($4/$20 effective 2026-12-01, max reasoning depth), alongside `gemini-4-argon` ($4/$20 effective 2026-12-01). All share a unified 1,048,576-token input+thinking+output window, 65,536 synchronous output cap, and long decode up to 1M with `background=True` (HTTP timeouts >=15 min). Neon and Hydrogen default to `thinking_level="high"` and support `low`/`medium`/`high`/`xhigh`; Carbon and Argon default to `medium` and cap at `high`; `minimal` is rejected with an error. Lower `thinking_level` instead of shrinking `max_output_tokens` (keep >=32,768 or default 65,536). Omit `temperature`/`top_p`/`top_k` (out-of-range returns `400`). Explicit caching (`cachedContents`/`caches.create`) is unsupported; implicit caching runs automatically on prompts >=4,096 tokens (95% discount -> $0.15/1M on Neon), so keep static instructions and shared context at the prefix and dynamic input last. Do not prompt via system instructions for raw-text JSON tool calls with zero declared tools (`MALFORMED_FUNCTION_CALL`) — declare native tools or use native `response_format` structured outputs. Use concise, direct, outcome-focused structure (Goal / Context / Task / Format / Verification) and drop redundant legacy scaffolding: Neon reduces redundant file reads, handles context compaction reliably, and reduces fabricated claims and agentic overreach. In Antigravity Managed Agents, `gemini-4-neon` runs standalone or paired with `gemini-4-hydrogen`. Deprecations: `gemini-3.5-flash` and `gemini-3.7-flash` are deprecated; `gemini-2.5-pro` and `gemini-2.5-flash` auto-routed on 2026-12-01; `gemini-3.1-flash-tts-preview` shuts down 2026-12-18. Practitioner notes from Philipp Schmid (2026-11-25, https://x.com/_philschmid/status/2125579472594223340; field observations, not a controlled benchmark) reinforce that conflicting global style bans burn Neon thinking tokens and can override the active request, few-shot tool examples narrow edge cases compared with strict schemas/CLIs, concise 1-line skill indexes route reliably with low turn-1 overhead, and visual references plus rendered-image checks improve layout, diagram, and video outputs. Uncertainty: local task parity and per-purpose `thinking_level` calibration remain unmeasured, and Google guidance still does not support a vendor-specific prompt deletion percentage; recheck on the next monthly refresh or Gemini 4 lineup update.

## Approved applicability update — 2026-10-21

The intended Google model is **Gemini 4 Argon**, confirmed by the user and [Google's exact model page](https://ai.google.dev/gemini-api/docs/models/gemini-4-argon), checked 2026-10-21. The [current Argon guide](https://ai.google.dev/gemini-api/docs/latest-model), checked the same day, recommends medium thinking as a starting point, workload evaluation across supported levels, and selecting the lowest level that meets the quality bar. Thinking and output share the response budget; lowering the output cap is not a substitute for effort control. Keep these settings in runtime adapters, not GLOBAL. The mutable latest-model URL now describes Argon, so the older Flash entry below retains only its dated scope.

The Astra and Opus 5.5 primary prompting pages below were rechecked 2026-10-21. Retain selective loading and explicit completion for Astra; calibrate Opus effort and display/continuation handling in its actual runtime. The approved local changes reduce unconditional workflow loading while preserving authorization, privacy, recovery, repository gates, and explicit domain phase stops. Source review and deterministic checks do not establish cross-model behavioral parity or qualify a blocking Judge.

## Current model applicability — 2026-10-05

This update covers the requested models. Older entries below are historical evidence, not current qualification. Retain outcome, authority, privacy, and evidence boundaries across models; correct observed runtime behavior at its narrowest owner.

- **Astra 6:** [Rethinking skills and prompts](https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra) and the [GPT-6 prompting guide](https://developers.openai.com/api/docs/guides/latest-model), accessed 2026-10-05, recommend precise skill triggers, selective document loading, less procedural scaffolding, explicit completion, and an audit for conflicting skill or `AGENTS.md` guidance. Review accumulated ask-first language for unnecessary pauses, while retaining actual external-action approval. The family guide says its examples address Astra behavior and must be evaluated on the selected GPT-6 model and workload; it does not establish that Astra-specific pruning transfers to Sol 6.1.
- **Sol 6.1:** [Model specifications](https://developers.openai.com/api/docs/models/gpt-6.1-sol), accessed 2026-10-02, describe a lower-cost complex-work candidate and recommend task comparison with Astra. Start with the shared contract; no local evidence yet establishes that Astra-specific prompting adjustments transfer to Sol 6.1.
- **Opus 5.5:** [Prompting guide](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5), accessed 2026-10-05, says existing Opus 5 prompts are a reasonable starting point. Calibrate effort separately; the default is `medium`. Diagnose quiet progress through display handling before adding repeated narration rules. Remove generic thinking instructions only after workload evaluation because the guide reports a chat-specific result and warns that suppressing re-examination can hide earlier mistakes.
- **Sonnet 5.5:** [Prompting guide](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-sonnet-5-5), accessed 2026-10-05, describes early check-ins at lower effort, possible skipped verification at `low`, and extra review or scope at higher effort. Keep explicit finish/check/stop criteria and repository gates. For current research, the guide recommends search for facts that may have changed and warns that per-tool harness notices can make genuine mid-turn user input look injected. Do not apply Astra or Opus pruning blindly to Sonnet.
- **Fable:** [Current overview](https://platform.claude.com/docs/en/models/fable-5-1/overview), accessed 2026-10-02, still lists Fable 5.1. No official Fable 5.5 was found; version-specific guidance for it remains unavailable. Preserve the 5.1 guidance below without relabeling it.
- **Gemini 3.8 Flash:** [Current model guide](https://ai.google.dev/gemini-api/docs/latest-model), [prompt design strategies](https://ai.google.dev/gemini-api/docs/prompting-strategies), and [managed-agent guide](https://ai.google.dev/gemini-api/docs/custom-agents), accessed 2026-10-05, identify Gemini 3.8 Flash as the current stable Flash generation and the managed-agent default. Keep critical instructions explicit and structure long context deliberately. `system_instruction`, `AGENTS.md`, skills, tools, and files remain additive layers, so remove only demonstrated duplication at the narrowest owner. Managed agents remain preview-only, without definition versioning or nested subagents; current Google guidance does not support a vendor-specific deletion percentage.

Recommended assessment direction: consolidate repeated process in GLOBAL and INDEX; keep local sources of truth, exact commands, approval and host boundaries. These are source-backed hypotheses for a reversible rewrite, not measured cross-model gains. Compare assembled contexts, including host instructions, before adopting changes; hold outcome and boundary cases fixed across exact model/runtime/effort tuples.

## Current model applicability — 2026-09-06

Use these findings when diagnosing a runtime or evaluating a migration. They do not add model-specific policy to every task, change the fleet route, or establish cross-model qualification. Keep the shared outcome, authorization, and evidence requirements unchanged. Test any adjustment against the actual host instructions and tool/display behavior; remove it when the observed need disappears.

- **Astra:** [OpenAI model guidance](https://developers.openai.com/api/docs/guides/latest-model), accessed 2026-09-06, now describes GPT-6 Astra. It identifies extra clarification, sensitivity to conflicting skills, detailed prose, and broad verification as behaviors to calibrate. Preserve explicit follow-through and completion boundaries; prune competing process. The URL is mutable and is no longer current evidence for Sol-specific behavior.
- **Sol:** the GPT-5.6 conclusions below are a historical 2026-08-25 observation. Reuse the common contract provisionally; qualify Sol separately on the same scenarios rather than inferring performance from Astra or silently treating a changed URL as fresh Sol evidence.
- **Opus 5:** [Anthropic prompting guidance](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5), accessed 2026-09-06, advises calibrating verbose narration and removing generic repeated checks that amplify proactive verification. Preserve repository-specific acceptance gates.
- **Fable 5.1:** [Anthropic prompting guidance](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5-1), accessed 2026-09-06, describes sparse progress updates and recommends inspecting client display behavior and suppressive instructions first. Also check follow-through and unintended scope expansion when observed. This is a distinct version from the Fable 5 reference below.
- **Gemini/Flash:** [Google prompt strategies](https://ai.google.dev/gemini-api/docs/prompting-strategies), accessed 2026-09-06, recommends direct structure, prominent critical constraints, and explicit task requirements. Preserve these during pruning. Model-specific date/cutoff or grounding examples apply only to their named version and task; do not freeze dates or impose extraction-only behavior on creative/product work.

The shared user experience is purposeful progress and a self-contained result. Corrections for an overly talkative model and a quiet model need not use identical wording. Host rendering, available tools, model version, and effort belong in the evaluation record; effort names do not demonstrate equivalent capability. This register is guidance, not evidence that every named model/runtime has passed the local suite.

## Anthropic

- Source: [The new rules of context engineering for Claude 5 generation models](https://claude.com/blog/the-new-rules-of-context-engineering-for-claude-5-generation-models)
- Publisher/date/access: Anthropic, published 2026-07-24; accessed 2026-08-03.
- Applies to: Claude Opus 5 and Fable 5, Claude Code, CLAUDE.md, skills, tools, and agent harnesses.
- Conclusion: remove duplicated and overly absolute scaffolding; rely more on model judgment; design expressive tool interfaces; use progressive disclosure; keep CLAUDE.md lightweight and focused on repository gotchas; keep skills opinionated but not overconstrained.
- Evidence gap: Anthropic reports no measurable coding-eval loss after removing over 80% of its own prompt for selected models, but that result is not a universal safe-deletion percentage for this repository.

- Source: [What's new in Claude Opus 5](https://platform.claude.com/docs/en/models/opus-5/whats-new-opus-5)
- Publisher/access: Anthropic, accessed 2026-08-25.
- Applies to: Claude Opus 5 agent and coding contexts.
- Conclusion: Opus 5 proactively checks its work. Repeated generic verification instructions can cause wasteful over-verification; retain explicit verification only when it defines evidence, risk control, or a completion gate.
- Evidence gap: model initiative does not replace deterministic tests or repository-specific acceptance criteria.

- Source: [A field guide to Claude Fable 5: Finding your unknowns](https://claude.com/blog/a-field-guide-to-claude-fable-finding-your-unknowns)
- Publisher/date/access: Anthropic, published 2026-07-06; accessed 2026-08-03.
- Applies to: Fable 5 long-horizon collaboration.
- Conclusion: outcome-focused context still needs explicit load-bearing unknowns; use code, tests, prototypes, rubrics, and plans as richer references, and allow iteration when implementation reveals unknowns.

- Source: [Choosing a Claude model and effort level in Claude Code](https://claude.com/blog/claude-model-and-effort-level-in-claude-code)
- Publisher/date/access: Anthropic, published 2026-07-07; accessed 2026-08-03.
- Applies to: Claude Code with Fable 5, Opus, and Sonnet.
- Conclusion: select larger models for ambiguous or knowledge-limited work and smaller models for routine work; use effort to control thoroughness, including files read, tools used, and verification. This supports the existing orchestrator/workhorse split without making one model universally preferred.
- Evidence gap: the article gives qualitative routing guidance, not repository-specific quality, latency, or quota measurements.

## OpenAI

- Source: [GPT-5.6 model guidance](https://developers.openai.com/api/docs/guides/latest-model)
- Publisher/access: OpenAI, accessed 2026-08-25.
- Applies to: GPT-5.6 Sol, Terra, and Luna prompting and agent workflows.
- Conclusion: OpenAI independently recommends leaner prompts, one statement per instruction, concise tool descriptions, explicit autonomy and approval boundaries, outcome-focused prompts, stopping conditions, and representative evals. This directly supports applying the same design direction to GPT-5.6.
- Evidence gap: OpenAI does not state that Anthropic’s exact prompt-removal percentage transfers to GPT-5.6. Treat cross-provider equivalence as a direction backed by separate guidance, not as a shared benchmark.

## Google

- Source: [Prompt design strategies](https://ai.google.dev/gemini-api/docs/prompting-strategies)
- Publisher/date/access: Google AI for Developers, updated 2026-06-10; accessed 2026-08-03.
- Applies to: Gemini 3.x prompt and agent design, including Gemini 3.6.
- Conclusion: keep instructions clear, direct, and consistently structured; place critical constraints early; structure long context deliberately; tune agent reasoning and completeness to the task.

- Source: [Building Managed Agents](https://ai.google.dev/gemini-api/docs/custom-agents)
- Publisher/date/access: Google AI for Developers, updated 2026-07-30; accessed 2026-08-03.
- Applies to: the `antigravity-preview-05-2026` Gemini API managed-agent preview, whose default model is Gemini 3.6 Flash.
- Conclusion: AGENTS.md, skills, system instructions, files, and tool selection are distinct additive layers. Use the closest layer for the information instead of duplicating it across all of them.
- Evidence gap: managed agents are preview-only, have no agent-definition versioning, and do not support subagent nesting. Google does not make Claude’s “remove most of the system prompt” claim. Preserve Gemini-specific structure and critical-instruction placement while removing only demonstrated duplication.

## Open-weight runtimes

- Source: [Qwen-Agent](https://github.com/QwenLM/Qwen-Agent)
- Publisher/access: Qwen team, accessed 2026-08-25.
- Applies to: current Qwen-family and compatible open-weight agent runtimes using tool calling or MCP.
- Conclusion: capable open-weight runtimes can use the same canonical outcome, schema, tool-interface, and progressive-disclosure contracts. Keep runtime adapters thin and validate structured output and tool behavior on representative repository tasks.
- Evidence gap: tool-calling support, parameter count, or an upstream benchmark does not establish parity for implementation, blocking audit, or synthesis. Qualify each model/runtime pair through the same dated capability receipt used for hosted models; malformed output or a missing required capability yields `HOLD`.

## Authored documentation and prose hygiene (`technical-writing` / `unslop`)

`GLOBAL.md` applies ASD-STE100 principles during build work (one main topic per sentence, one action per instruction, avoiding idioms and unexplained abbreviations, while keeping recommendation, reason, tradeoff, and evidence clear). When authoring standalone documentation deliverables (READMEs, RFCs, architecture docs, user guides, or pull-request descriptions), layer these rules without relaxing factual precision:

- **Pick one Diátaxis mode per document or section:**
  - *Tutorial* (learning through action),
  - *How-to* (completing a specific task),
  - *Reference* (dry, exact facts and contracts), or
  - *Explanation* (tradeoffs, rationale, and mental models).
- **Use the codebase as the word list:** write the exact symbol, file, flag, or command name rather than a synonym or abstract metaphor.
- **Cut AI-slop patterns (`unslop`) across all prose surfaces:**
  - Remove superficial `-ing` participial tails ("highlighting...", "ensuring...", "fostering..."); state the concrete effect or delete.
  - Replace vague attributions ("experts believe", "industry reports suggest") with named sources or delete.
  - Replace AI filler vocabulary ("delve", "crucial", "pivotal", "tapestry", "interplay", "serves as", "boasts", "not just X, but Y") with plain verbs ("is", "has", "use", "do").
  - Do not force ideas into artificial groups of three or pad conclusions with generic restatements.
