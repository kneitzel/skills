---
name: maintain-product-docs
description: Create or update current product specifications, implementation references, operations instructions and user guides by capability. Trace changed behavior or rule IDs into shared Markdown sections.
---

# Maintain Product Docs

Resolve `../../scripts/suite.py` from this skill directory. In the following commands, replace `DOC` with the Python 3.11+ interpreter, `-I` and the quoted absolute path to that script. Keep the caller’s working directory. Read [command inputs](../../references/commands.md) before the first run. Stop on invalid inputs and report any unavailable evidence.

## Establish current truth

Read the Project instructions, glossary, decisions, ticket and actual candidate. Respect any local authoring policy. Start from the [chapter template](../../templates/chapter.md) when there is no index. Distinguish released, integrated and local behavior with a date and revision. If the documentation starts empty, inventory capabilities, actors, boundaries and operational tasks. Make an index with capability and handbook navigation. Write the first complete vertical section before applying automated checks. List unassessed areas explicitly.

Run `DOC maintain-product-docs --settings SETTINGS --out IMPACT [--rule ID] [--changed PATH]` in the invocation directory. Paths are Project-relative. Repeat inputs for multiple changes. Omit both to inventory all rules. Inspect `scope.json` and `impact.md`. Always follow called code and adjacent capabilities yourself. File matches can be broad and unmapped changes need investigation.

## Edit the source chapters

For each candidate compare the agreed outcome to implementation, executable assertions and operational evidence. Edit the Project's Markdown in place when asked to maintain it. Keep current product facts separate from historical ticket rationale. Preserve stable IDs. Mark observations, discrepancies and open decisions visibly. Do not silently turn an observed bug into a rule.

- Maintain a `Functional specification` table with ID, initial state and action, expected outcome. Add concrete examples and boundaries.
- Explain implementation responsibilities, dependencies, failure paths and direct code links. Update diagrams for real relationship changes.
- Record operational prerequisites, verification steps, expected results, failures, recovery and platform limits. Maintain a `Verification by rule` table with one row per rule, code and evidence links, and known gaps.
- Write user tasks in the user's vocabulary. Put a unique `doc` marker immediately below a selected heading and optional `relates` next. End at the next heading. Preserve stable IDs. Check `documentation.handbooks` for ordered role sections, specification chapters, appendices and approved references. The player guide uses its existing index. Check cross-capability navigation both ways.
- Inspect indirect effects even if the scope lists one file once. Multiple line links to that file produce one reason per rule. Trace dependencies across repositories and confirm which artifact a consumer actually loads.

Run the impact lookup again. Mark each affected chapter changed, checked unchanged with reason, or unresolved in the ticket. Hand the same settings, rule IDs and outcomes to verification. Use the [reference](../../references/commands.md) for the syntax.

## First chapter and review example

For a project with an index at `docs/README.md`, add a relative link to
`export.md` in that directory. Use the template only for missing content.
Adapt both source links, their line numbers and the rule to the actual checkout.
Keep the two table headings stable for discovery. Write the new prose in
the configured language. Preserve existing source text, identifiers and quotes.

A review might record "Export a list changed because even an empty file now
includes a header. Retry instructions checked unchanged because destination
handling does not depend on row count. Encoding remains open pending a test
with non-ASCII input." Record the reasons against the affected sections.
