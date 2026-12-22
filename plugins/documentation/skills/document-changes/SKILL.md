---
name: document-changes
description: Build an effort or release change overview across tickets and independent repositories. Reconcile integrated Git ranges with ticket reports, reversals, unassigned changes and risks.
---

# Document Changes

Follow the [remaining check conventions](../../references/remaining-checks.md). Compare the gap registers before and after the change. List new automation separately from newly demonstrated environments. Preserve release relevance and remaining acceptance owners in the review.

Read the [product workflow](../../references/product.md). Before completion reconcile every accepted change with the current product specification. Incorporate architectural decisions and effects on evidence. Record rejected alternatives, ticket history and reviews only in the external tracker.

Compare the integrated result with the [functional descriptions](../../references/product.md#functional-descriptions) and rules in each affected project. Check that the end-to-end task, its boundaries and dependencies still make sense after combined or reverted changes. Reconcile any drift before closing the effort.

Reconcile [test links](../../references/test-links.md) per project after integration. Check removed or renamed rules, missing tests, changed line links and any new manual-only or unmapped rules. Keep identical IDs in different products separate.

Reconcile moved handbook sections and upstream links across checkouts. Report splits, intentional exceptions, dropped duplicates and effects on readers. Check that the integrated application still has one primary manual per audience.

Follow the [product layout](../../references/layout.md). Group integrated changes by product, module and workflow. Reconcile moves, stable IDs and downstream references across the exact landed ranges.

Resolve `../../scripts/suite.py` from this skill directory. In the following commands, replace `DOC` with the Python 3.11+ interpreter, `-I` and the quoted absolute path to that script. Keep the caller’s working directory. Read [command inputs](../../references/commands.md) before the first run. Stop on invalid inputs and report any unavailable evidence.

## Reconcile a complete effort

Use the tracker map, parent spec, approved decisions and individual ticket evidence. Respect any local review policy. Identify the original effort baseline and the integrated head separately for each repository. Confirm an exact comparison for each ticket including merges. Use the first parent only when it represents the intended before state.

Prepare the TOML manifest in the [integration guide](../../references/integration.md). Run `DOC document-changes --manifest FILE --out OUT` in the invocation directory. Pin full commit IDs. Keep local-only work and historical comparisons outside the ancestry chain separate. Reconstruct the applicable landed range after a squash and link the original evidence. Never fabricate ancestry.

Read `changes.md` and `changes.json`. Inspect net paths, overlaps, touched paths without a net change and changes outside the ticket comparisons. A path match is a lead. Check content and intent before calling a change a reversal or assigning ownership. Inspect new, renamed and deleted files and changes on merge parents. Count each repository and path once. Account separately for local edits and integrations outside Git.

Write the durable overview in the effort directory. Open with user-visible effects, compatibility and unresolved decisions. Link every ticket and report, including reverted work. Group changes by responsibility and explain cross-project contracts, coordinated versions, integration checks, documentation and rights. Preserve individual conclusions and distinguish integration evidence. Refresh the product chapters and verify the actual integrated candidate before building. Keep publication separate.
