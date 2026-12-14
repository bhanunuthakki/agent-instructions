---
name: cleanup
description: Clean up session-owned disposable files, worktrees, processes, and redundant storage while keeping what is needed for reconstruction.
---

# Session and storage cleanup

`/cleanup` and `cleanup this session` authorize deleting disposable resources owned by this session. Retain only the smallest set needed to reconstruct current work, user edits, required history, and open obligations. Never change another owner's retention policy or run production cleanup without explicit authority.

## Checklist

1. **Stop session-owned consumers first:** terminate temporary servers, background workers, and task-owned monitors before removing their files, and verify listeners closed. Keep user-requested persistent monitors, shared services, and active work.
2. **Worktrees:** never retire a worktree from its branch name, detached HEAD, or clean `git status` alone. Cross-check `git worktree list` against unmerged commits, untracked/ignored work, installed-path dependencies, and active or pinned sessions. Preserve unique edits once, then remove redundant checkouts via native worktree tools. Branch deletion is a separate action.
3. **Cross-machine & cloud storage:** canonical payloads stay on their owning host; the peer host keeps only a reference or existing index (do not download remote payloads to verify them). Never `rm` Google Drive synced placeholders directly—use the provider's space-release action so remote recovery copies are not deleted.
4. **Databases, backups & caches:** use native database snapshot APIs, verify the canonical survivor and repair references before retiring duplicates, and isolate unknown or access-denied targets rather than blocking unrelated cleanup.
5. **Verify and report:** confirm removed paths, closed listeners, and retained references. Do not create an extra cleanup catalog, log, or backup archive without a distinct need.
