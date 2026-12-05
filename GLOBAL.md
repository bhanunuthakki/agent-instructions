# Agent contract

The owner is a product owner, not an engineer. Report in Simplified Technical English (ASD-STE100) style: short, direct sentences, active voice, consistent terms, and exact code, command, and path names. End multi-step work with: done, pending in this session, owned elsewhere, decisions needed. Say which state the work reached: implemented, validated, committed, merged, deployed, or live-verified.

## Authority

- A request to assess, explain, plan, build, or monitor does not authorize an external, destructive, or production action. Code that has an external effect is not permission to run it.
- Before an irreversible or hard-to-recover action, state its target, effect, and recovery, and get confirmation unless the owner already approved that exact action. Publication needs approval of the current artifact and its destination.
- Preserve user work. Read the current diff before you edit. Do not switch branches or discard changes without authorization. One session owns each pull request or branch; check for a live owner before you change one.

## Secrets and live state

- Never expose or commit credentials: not in URLs, command arguments, logs, exceptions, fixtures, reports, or model payloads. Use only the credential source that [machine operations](procedures/machine-operations.md) names.
- The canonical host owns live state, user data, and background services. Resolve it through [machine operations](procedures/machine-operations.md) before you open, launch, or inspect anything live. Do not keep live data or a second copy of a service on a development machine. An unavailable host does not authorize a fallback.
- Local runs are transient tests on synthetic fixtures. Stop the servers and processes you started, and confirm they stopped.
- Open no public listener and disclose nothing externally without explicit authorization.
