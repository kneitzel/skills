---
name: document-changes
description: Build an effort or release change overview across tickets and independent repositories. Reconcile integrated Git ranges with ticket reports, reversals, unassigned changes and risks.
---

# Document Changes

Resolve `../../scripts/suite.py` from this skill directory. In the following commands, replace `DOC` with the Python 3.11+ interpreter, `-I` and the quoted absolute path to that script. Keep the caller’s working directory. Read [command inputs](../../references/commands.md) before the first run. Stop on invalid inputs and report any unavailable evidence.

## Reconcile a complete effort

Use the tracker map, parent spec, approved decisions and individual ticket evidence. Respect any local review policy. Identify the original effort baseline and the integrated head separately for each repository. Confirm an exact comparison for each ticket including merges. Use the first parent only when it represents the intended before state.

Prepare the TOML manifest in the [integration guide](../../references/integration.md). Run `DOC document-changes --manifest FILE --out OUT` in the invocation directory. Pin full commit IDs. Keep local-only work and historical comparisons outside the ancestry chain separate. Reconstruct the applicable landed range after a squash and link the original evidence. Never fabricate ancestry.

Read `changes.md` and `changes.json`. Inspect net paths, overlaps, touched paths without a net change and changes outside the ticket comparisons. A path match is a lead. Check content and intent before calling a change a reversal or assigning ownership. Inspect new, renamed and deleted files and changes on merge parents. Count each repository and path once. Account separately for local edits and integrations outside Git.

Write the durable overview in the effort directory. Open with user-visible effects, compatibility and unresolved decisions. Link every ticket and report, including reverted work. Group changes by responsibility and explain cross-project contracts, coordinated versions, integration checks, documentation and rights. Preserve individual conclusions and distinguish integration evidence. Refresh the product chapters and verify the actual integrated candidate before building. Keep publication separate.
