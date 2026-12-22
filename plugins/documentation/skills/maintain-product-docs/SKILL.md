---
name: maintain-product-docs
description: Create or update current product specifications, implementation references, operations instructions and user guides by capability. Trace changed behavior or rule IDs into shared Markdown sections.
---

# Maintain Product Docs

Follow the [remaining check conventions](../../references/remaining-checks.md). Update the functional status and the remaining acceptance procedure independently. Reconcile each incomplete ID with the project register and keep the original evidence scope when adding a runner.

Read the [product workflow](../../references/product.md). Start with the specification. Reconcile the accepted change with its rules and architecture before implementation and verify the actual result at handoff. Update the product assessment, linked guides and reader paths together.

Write the [functional description](../../references/product.md#functional-descriptions) before the rule table in each capability. Tell a short story in the reader’s terms. Explain the goal, use case, handoffs and limits. When rules change, revisit the story and its neighboring workflows. Keep the specific acceptance conditions in the rules.

Maintain [test links](../../references/test-links.md) alongside the rule, the specific outcome and its evidence. Put the stable ID on each relevant test, including non-JUnit checks. Keep chapter links and line references current after edits.

Write one continuous manual per application audience. Introduce the task, give the steps and result once, then link to recovery and design as needed. Keep library chapters with their modules. Preserve anchors, rule IDs and marked section IDs when consolidating.

Follow the [product layout](../../references/layout.md). Use the chapter candidates in scope.json. Split by task or audience when needed. Update source introductions, index links and edition bindings together.

Resolve `../../scripts/suite.py` from this skill directory. In the following commands, replace `DOC` with the Python 3.11+ interpreter, `-I` and the quoted absolute path to that script. Keep the caller’s working directory. Read [command inputs](../../references/commands.md) before the first run. Stop on invalid inputs and report any unavailable evidence.

## Establish current truth

Read the Project instructions, glossary, decisions, ticket and actual candidate. Respect any local authoring policy. Start from the [specification](../../templates/SPECIFICATION.md) and [verification](../../templates/VERIFICATION.md) templates for a new product. Distinguish released, integrated and local behavior with a date and revision. If the documentation starts empty, inventory capabilities, actors, boundaries and operational tasks. Make an index with capability and handbook navigation. Write the first complete vertical section before applying automated checks. List unassessed areas explicitly.

Run `DOC maintain-product-docs --settings SETTINGS --out IMPACT [--rule ID] [--changed PATH]` in the invocation directory. Paths are Project-relative. Repeat inputs for multiple changes. Omit both to inventory all rules. Inspect `scope.json` and `impact.md`. Always follow called code and adjacent capabilities yourself. File matches can be broad and unmapped changes need investigation.

## Edit the source chapters

For each candidate compare the agreed outcome to implementation, executable assertions and operational evidence. Edit the Project's Markdown in place when asked to maintain it. Keep current product facts separate from historical ticket rationale. Preserve stable IDs. Mark observations, discrepancies and open decisions visibly. Do not silently turn an observed bug into a rule.

- Maintain each `Functional specification` table in the central specification with ID, initial state and action, expected outcome. Add concrete examples and boundaries.
- Explain implementation responsibilities, dependencies, failure paths and direct code links. Update diagrams for real relationship changes.
- Record operational prerequisites, verification steps, expected results, failures, recovery and platform limits. Maintain a `Verification by rule` table with one row per rule, code and evidence links, and known gaps.
- Write user tasks in the user's vocabulary. Put a unique `doc` marker immediately below a selected heading and optional `relates` next. End at the next heading. Preserve stable IDs. Check `documentation.handbooks` for ordered role sections, specification chapters, appendices and approved references. The player guide uses its existing index. Check cross-capability navigation both ways.
- Inspect indirect effects even if the scope lists one file once. Multiple line links to that file produce one reason per rule. Trace dependencies across repositories and confirm which artifact a consumer actually loads.

Run the impact lookup again. Mark each affected chapter changed, checked unchanged with reason, or unresolved in the ticket. Hand the same settings, rule IDs and outcomes to verification. Use the [reference](../../references/commands.md) for the syntax.

## First chapter and review example

For a project with an index at `docs/README.md`, add a relative link to
`export.md` in that directory. Use the template only for missing content.
Adapt both source links, their line numbers and the rule to the actual checkout.
Keep the verification table in the chapter and link back to its requirements. Write the new prose in
the configured language. Preserve existing source text, identifiers and quotes.

A review might record "Export a list changed because even an empty file now
includes a header. Retry instructions checked unchanged because destination
handling does not depend on row count. Encoding remains open pending a test
with non-ASCII input." Record the reasons against the affected sections.
