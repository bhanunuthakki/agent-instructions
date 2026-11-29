---
name: mockup-review
description: Redesign or review an existing application page through an observed mockup, task hypothesis, and proportional implementation notes. Use for mockups, redesigns, visual revisions, or design review before production implementation.
---

# Mockup Review

Keep mockup approval separate from production implementation. A prototype may be interactive, but it must not silently become a live route, writer, or source of truth. The normal posture for a personal/local tool is an observed mockup, a clear user-task hypothesis, and compact implementation notes—not a program-management exercise.

## Default review loop

1. Inspect the current diff, existing rendered page, active design contract, executable guards, and production import path. Determine whether a mockup is isolated or production-derived.
2. Use the lightweight `grill-me` route when an unresolved product choice would materially change the design. Select the `conform`, `evolve`, or `explore` expression posture under `frontend-quality`. For a material runnable surface, capture the baseline and exercise the primary task. State the primary user, dominant action, information order, observable friction, and smallest expected improvement; for expressive work, also state the intended response, identity constraints, candidate signature idea, references, and anti-goals.
3. Preserve truth: identify visible data as live, derived, owner-ratified, draft, stale, unavailable, illustrative, or proposed. For retained or added controls, note user intent, read-only versus mutating behavior, and unresolved behavior.
4. Record whether the mockup composes an existing registered family or explores a proposed family. For `explore` and consequential expressive `evolve`, complete the creative workflow routed by `frontend-quality`. For `conform`, compose the fewest existing roles and primitives. After selection, perform the whole-page reduction pass: remove decorative variation, redundant containers, repeated titles/subtitles, and secondary grammars that do not carry the task or chosen identity.
5. Verify the mockup at affected widths and states, including applicable keyboard/focus, overflow, console, and network evidence. Record browser/renderer evidence and explicit gaps.

Use focused structural tests where the repository supports them. A mockup, layout, or styling pass renders stored data only: no LLM calls and no change to APIs, persistence, schemas, migrations, jobs, or live routes.

For a redesign, first list the decisions the user makes on the page and what a domain practitioner needs for each. Unless the user supplied a direction, show two or three clearly different layouts, not styling variants, through the creative workflow; render the chosen layout on real data before production work. If the redesign stalls inside a rejected frame, restart from the user needs in a fresh context that does not carry the rejected layout. Outside a redesign, compare alternatives only when the user requests it or a material open choice benefits from it. A clear direction may proceed to one complete prototype. Render in realistic, privacy-safe context and keep exploration outside production imports. State material implementation implications and select a direction before implementing it.

## Compact handoff

For normal personal/local work, hand off:

- approved artifact/revision and user-visible outcome;
- task exercised, widths/states observed, deterministic checks, and verification gaps;
- data-truth and interaction notes for changed visible values/controls;
- a short Keep / Change / Unknown implementation note with exact seams.

Approval covers only the revision shown. A later material revision reopens visual approval; production implementation needs authorization for that action, which may already exist in the current task.

A requested isolated mockup authorizes prototype-only code or CSS that does not touch production imports, live state, or external services. This ordinary prototype is not a waiver of a production control. Ask only when the proposed experiment crosses an additional protected boundary. Label and isolate it, exclude it from production imports and live state, and discard it or recompose the approved direction through the production project's registered masters. Approval never promotes prototype code into production.

## Escalate only when the handoff is consequential

Use the expanded discovery and implementation package only when the user explicitly requests a **production implementation handoff**, the redesign is consequential and multi-surface, or the work is a commercial transition. Then, proportionate to risk:

- run bounded existing-page, backend-capability, and implementation-delta discovery (three read-only workers only when delegation is available and useful);
- maintain complete data-truth and interaction registers for every affected visible value/control, including typed payloads, freshness, degradation, authorization, idempotency, and error states;
- produce a durable requirements artifact with an exhaustive boundary census, acceptance trace, delivery decomposition, and release/rollback matrix; and
- reconcile an approved delivery roadmap or Linear only when tracking exists and the user authorized those writes. Read back every external write.

Unknowns remain visible; illustrative fixtures never become a claim of backend capability. Route operational changes through the project’s operations-governance owner. The expanded package is an implementation handoff, not a prerequisite for an ordinary mockup review.
