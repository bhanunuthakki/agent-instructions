---
name: machine-operations
description: Resolve Mac credential sources (OpenRouter, Linear, Gemini), HTTP secret redaction, or live-host authority before cross-machine work. Grants no spend or production authority.
---

# Machine operations

Use this adapter before OpenRouter, Linear, Gemini API, credential-resolution, or cross-machine operations. Never read an entire secret-bearing file into tool output or model context; load only the named variable inside the process that needs it.

## Credentials on this Mac

- **OpenRouter:** Use `OPENROUTER_API_KEY` from `/Applications/agent-instructions/.env` when the active project has no narrower credential. Load only that variable at runtime; never print, copy, or commit it. If unavailable, report the blocker without searching for other credentials.
- **Linear:** Use `LINEAR_API_KEY` from `/Applications/agent-instructions/.env` (same runtime-only rule) with `/Applications/agent-instructions/snippets/linear_cli.py`. If unavailable, report the blocker without searching unrelated files.
- **Gemini API:** Resolve `GEMINI_API_KEY` from the active project's `.env` first, then `/Applications/agent-instructions/.env`. For subagent delegation (for example, from Claude Code), prefer the subscription-backed Antigravity CLI (`agy -p`) over metered `GEMINI_API_KEY`.

## Canonical host and live services

- Resolve private host identities and routes through `<private-state-root>/operations/HOSTS.md`; its adjacent `JOBS.md` owns the job register. The private-state root is the absolute `AGENT_INSTRUCTIONS_PRIVATE_STATE_ROOT` when set, or `<instruction-checkout>/.private-state` by default.
- Inspect the live target's current listener, service, and scheduler configuration read-only first. If the registry is unavailable or disagrees with the live host, report the discrepancy without guessing a fallback or changing production.
- For "pull and open latest", "launch", or live inspection: open the verified canonical route (never substitute Mac localhost or start a second operational instance). A source pull does not deploy the canonical service or transfer state ownership.
- For local test servers: use isolated synthetic fixtures only (exclude live databases, user plans, production credentials, and scheduled writers). Track child PIDs, terminate the server when verification ends, and verify its listener closed.

## Credential-safe logs and exceptions

- HTTP client errors (`requests.HTTPError`, timeouts, connection errors) embed full request URLs and query strings in `str(exc)` and `__context__`.
- Prefer auth headers (`Authorization: Bearer ...`, `x-api-key`) over URL query parameters.
- Route untrusted strings, response bodies, and exception text through the repository's single `redact()` helper (masking `apikey`, `api_key`, `access_token`, `auth_token`, `password`, `secret`, `Bearer` tokens, and JSON secrets while keeping parameter names) before logging.
- Wrap propagated HTTP errors with a sanitized domain exception raised `from None` (and redact retained exception objects at telemetry boundaries).
