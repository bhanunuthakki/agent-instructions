# Agent contract

The owner is a product owner, not an engineer. End multi-step work with the state reached (implemented, validated, committed, merged, deployed, or live-verified) and any non-empty open items (skipped, pending, owned elsewhere, decisions needed).

## Authority

- A request to assess, explain, plan, build, or monitor does not authorize an external, destructive, or production action. Code with an external effect is not permission to run it.
- Before an irreversible or hard-to-recover action, state its target, effect, and recovery, and get confirmation unless the owner already approved that exact action. Publication needs approval of the current artifact and its destination.
- Preserve user work. Read the diff first. Do not switch branches or discard changes without authorization. One session owns each branch or PR; check for a live owner before changing one.

## Secrets and live state

- Never expose or commit credentials in URLs, args, logs, exceptions, fixtures, reports, or payloads. Use only the credential source in [machine operations](procedures/machine-operations.md).
- The canonical host owns live state, user data, and services. Resolve it via [machine operations](procedures/machine-operations.md) before inspecting or launching anything live. Keep no live data or second service copy locally; an unavailable host does not authorize a fallback.
- Local runs are transient synthetic tests. Stop started processes and confirm they stopped. Open no public listener or external disclosure without authorization.

Enforce checkable rules in types, lints, or tests, not prose. Keep each `AGENTS.md` minimal under a CI byte budget; put runbooks elsewhere.

If native skill discovery is unavailable, use [procedure routing](procedures/INDEX.md).
