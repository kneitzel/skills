---
name: verify-documentation
description: Check documented rules against implementation and assertions, reassess evidence after changes, or reconcile open verification gaps with local tickets.
---

# Verify documentation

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
   Keep the evidence file outside the source tree. Use the project's language.
3. Resolve the [suite](../../scripts/suite.py) from this skill directory.
   Run the following in the same working directory as the settings command.
   Replace SUITE with its absolute path and use a dedicated output directory.
   Append `--journal JOURNAL` only for a live review of this checkout. Add
   `--tickets DIR` to check a local backlog.

       python -I SUITE verify-documentation --settings SETTINGS --out CHECKS --outcomes FILE

4. Read `verification.md` and `verification.json`. On malformed inputs, stop,
   correct them and rerun. If blocked, report the specific missing evidence
   or decision before any approval. Keep standards and specification findings
   separate. A local preview may still help review the gaps.
5. Link the reviewed findings to the owning ticket when requested. Recheck
   changed sources and evidence before building. Keep ticket creation,
   resolution, approval and publication separate.
