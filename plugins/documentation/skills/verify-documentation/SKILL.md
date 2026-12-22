---
name: verify-documentation
description: Check documented rules against implementation and assertions, reassess evidence after changes, or reconcile open verification gaps with local tickets.
---

# Verify documentation

Follow the [remaining check conventions](../../references/remaining-checks.md). Reconcile the register against every incomplete outcome. Check actual run evidence per host, distinguish a skipped check from a pass and report explicit release blockers.

Read the [product workflow](../../references/product.md). Verify against the project specification and its local Markdown assessments. Ensure the evidence can be read after removing the workspace. Check each outcome and any unresolved decision.

Review each [functional description](../../references/product.md#functional-descriptions) against the rules, actual usage and limits. Trace the scenario across capability boundaries. Flag unsupported promises and rules that contradict the described task. The parser detects missing prose only. Passing it cannot establish that the account is accurate or complete.

Check [test links](../../references/test-links.md) in both directions. Inspect the rule inventory, unknown IDs, evidence mismatches and manual-only or unmapped rules. Review every claimed effect against the assertion and run result. A tag alone cannot prove coverage.

Check that each continuous application manual contains its own chapters in reading order. Test in-page navigation, role boundaries and links from the index. Check for duplicate procedures and orphaned old paths. Preserve library module checks.

Follow the [product layout](../../references/layout.md). Check the declared module set against the build, missing entry links, unreachable pages and unique rule and section IDs. Confirm scope and audience manually.

Start with the candidate checkout, its resolved settings, the rule and
verification tables, the relevant assertions and actual run evidence.
Read applicable project instructions, review standards and rights constraints.
Use the [assessment format](../../references/verification.md) for the inputs
and the optional backlog check.

1. For each rule, separate independent effects into stable outcome IDs. Check
   the initial state, real trigger, asserted value and timing or persistence.
   Inspect the code at each cited location. A test name, green run or coverage
   percentage alone cannot establish the assertion.
2. Record each reviewed outcome and missing check. Preserve open decisions,
   mark critical gaps explicitly and reconcile IDs with the previous inventory.
   Store assessments and their evidence references in the project. Keep raw runs and review journals outside. Use the project's language.
3. Resolve the [suite](../../scripts/suite.py) from this skill directory.
   Run the following in the same working directory as the settings command.
   Replace SUITE with its absolute path and use a dedicated output directory.
   Append `--journal JOURNAL` only for a live review of this checkout. Add
   `--tickets DIR` to check a local backlog.

       python -I SUITE verify-documentation --settings SETTINGS --out CHECKS

4. Read `verification.md` and `verification.json`. On malformed inputs, stop,
   correct them and rerun. If blocked, report the specific missing evidence
   or decision before any approval. Keep standards and specification findings
   separate. A local preview may still help review the gaps.
5. Link the reviewed findings to the owning ticket when requested. Recheck
   changed sources and evidence before building. Keep ticket creation,
   resolution, approval and publication separate.
