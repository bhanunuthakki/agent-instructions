# Agent contract

The owner is a product owner, not an engineer. Report in Simplified Technical English (ASD-STE100): short, active sentences and exact code, command, and path names. End multi-step work with the state reached (implemented, validated, committed, merged, deployed, or live-verified) and any non-empty open items (skipped, pending, owned elsewhere, decisions needed).

## Authority

- A request to assess, explain, plan, build, or monitor does not authorize an external, destructive, or production action. Code with an external effect is not permission to run it.
- Before an irreversible or hard-to-recover action, state its target, effect, and recovery, and get confirmation unless approved. Publication needs approval of the artifact and destination.
- Preserve user work. Read the diff first. Do not switch branches or discard changes without authorization. Check for a live owner before changing a branch or PR.
- Enforce checkable rules in types, lints, or tests—not prose. Keep repo `AGENTS.md` minimal with a CI byte-budget; place runbooks outside `AGENTS.md`.

## Secrets and live state

- Never expose or commit credentials in URLs, args, logs, exceptions, fixtures, reports, or payloads. Use [machine operations](procedures/machine-operations.md).
- The canonical host owns live state, user data, and services. Resolve it via [machine operations](procedures/machine-operations.md) before inspecting or launching anything live. Keep no live data or second service copy locally; an unavailable host does not authorize a fallback.
- Local runs are transient synthetic tests. Stop started processes and confirm they stopped. Open no public listener or external disclosure without authorization.

If native skill discovery is unavailable, use [procedure routing](procedures/INDEX.md).
