---
name: baseline-product-docs
description: Inventory or resume documentation for an existing product, including projects with no docs or ticket history. Choose inventory, guided or autonomous review. Use maintain-product-docs for an individual change.
---

# Establish a product baseline

Follow the [remaining check conventions](../../references/remaining-checks.md). Inventory remaining checks by type and environment. Highlight missing platform, device and operator evidence separately from implementation work.

Read the [product workflow](../../references/product.md). Establish one self-contained product specification, including architectural decisions. Preserve the active outcomes and local evidence. Inventory-only mode proposes this migration without edits.

For each capability, identify who needs it, the goal, a normal scenario, related capabilities and a meaningful limit. Flag missing [functional descriptions](../../references/product.md#functional-descriptions) even when all rules have evidence. Confirm purpose with users or existing product material before generalizing from tests.

Inventory [test links](../../references/test-links.md) by product rule. Distinguish automated, manual-only and unmapped behavior. Inspect actual assertions before adding IDs. Leave purely technical checks independent.

Classify the product before assigning chapters. For an application, map the same workflow across continuous handbooks by rule and stable section ID. Keep reusable libraries organized by module. Flag duplicated short and long instructions.

Follow the [product layout](../../references/layout.md). Inventory separately usable modules, workflows, missing entry points and legacy trees. Propose owners for shared facts before moving chapters.

Read the project's instructions and any existing documentation, glossary and
decisions. Identify the selected checkout, scope, revision and differences
between local, integrated and released behavior. Preserve local changes.
Leave product behavior unchanged.

## Start or resume

1. Resolve `../../scripts/suite.py` from this skill's directory. Keep the
   caller's working directory. Follow the [command and file examples](../../references/baseline.md)
   to run `settings` for the target checkout, then `baseline-product-docs`
   with that settings file and a dedicated output directory. For an existing
   baseline use its original output directory and reviewed `--plan`.
2. Read `inventory.md` and `work.md`. Trace entry points, settings, dependencies,
   storage, recovery, installation and disabled features. Reconcile unmatched
   files against real workflows. Names and links are leads only.
3. For a new baseline, copy `suggested.toml` outside generated output. Merge
   aliases, split overly broad groups, add missing capabilities and bind actual
   evidence. Assign stable IDs and prioritize high-risk and common operations.
   Run again with the reviewed plan. Stop on invalid paths, stale submissions
   or hand-edited output. Preserve those inputs and report the corrective step.

## Choose the requested scope

- **A · Inventory.** Return the inventory, proposed plan and known omissions.
  Stop before any chapter edits or review submissions.
- **B · Guided.** Show the first active card with a normal case and a boundary
  or failure. Wait for the user's answer. Record their decision, owner and
  date for this card only, then stop. Never invent an answer.
- **C · Autonomous** (default). Work through active cards in priority order,
  honoring any positive batch limit. Keep unresolved questions visible while
  progressing on independent work. Group remaining decisions for the user.

## Review and hand off

For each active card examine source, test assertions, specification, user tasks,
operations and release context. Distinguish observed behavior, confirmed promises
and uncertainty. Use `maintain-product-docs` for current chapters. If needed,
create the index and one complete capability before product verification.
Respect the configured language and any explicit edition language.

Refresh the plan and rerun after changes. Copy only reviewed rows from the
generated template to a separate file. Explain evidence and remaining gaps.
Submit with `--record`, keeping the same plan. Do not mark an unsupported view
current. Report the scope, tested revision, reviewed and stale views, unmapped
leads and questions. Check these even when no card is active. Hand reviewed
claims to `verify-documentation` before building local editions. Keep ticket
creation, product decisions and publication separate.
