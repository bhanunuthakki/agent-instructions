---
name: data-foundation
description: Design or change durable application state, schemas, data pipelines, or sources of truth with local-first simplicity, explicit lifecycle and recovery.
---

# Data Foundation

Build the smallest trustworthy data layer for the product's real use. Default to local, single-user storage: the simplest durable store that meets integrity, query, backup, and recovery needs. Add identity, sync, or tenancy only when actual users or topology require it.

## Data contract

Before adding or changing persistence, identify:

- **Authority:** one canonical writer and source of truth for each concept. Label derived views, caches, indexes, snapshots, drafts, and external evidence as such.
- **Identity and time:** stable business keys, attempt/run identity, timezone and period semantics, point-in-time or as-of behavior, revisions, and ordering.
- **Boundaries:** validate untrusted input into typed schemas; make units, currency, locale, nullability, and enums explicit where applicable.
- **Writes:** transaction boundary, idempotency, concurrency owner, deduplication rule, and behavior on partial failure or retry.
- **Sources:** prefer one broad reliable source to per-entity scrapers. Judge a source by its completeness for the content the product needs, not by its nominal tier.
- **Lineage:** source, capture time, transformation/version, and enough provenance to reproduce or explain consequential records.
- **Lifecycle:** creation, correction, supersession, retention, deletion, export, backup, restore, and cleanup ownership.
- **Evolution:** forward migration and backfill strategy, compatibility window when needed, rollback or recovery plan, and deterministic verification.
- **Use:** actual query and volume evidence for indexes, caches, partitions, or a database change. Do not scale from imagination.

Keep the active store to active entities and the latest authoritative state; move raw, unprocessed, and archive data to cold storage, and remove dead tables. Do not add a second persisted representation when a query or projection suffices. Do not use an execution attempt ID as a logical idempotency key. Do not claim a backup without a restore check.

## Handoff

Report the source of truth, read/write owners, schema or contract changes, migration/backfill and recovery evidence and retained data risks.
