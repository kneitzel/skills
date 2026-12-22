# The project owns the current product

A reader with only the checkout can read the entire specification, see the
current evidence and follow each handbook in a Markdown viewer. No generated
edition, external ticket or workspace file is required. Use one documentation
tree per independently documented product. Keep existing product language.

## Change workflow

1. Read the current specification first. Locate the actors, constraints,
   decisions, affected rule IDs and dependent capabilities. Check the
   assessments and direct consumers. Record gaps explicitly.
2. Keep the proposed delta, acceptance criteria, history, reviews and journal
   in a separate workspace or tracker. Link from the change to the product.
   Resolve conflicting requirements before treating them as commitments.
3. Before implementation write the agreed behavior and architectural
   consequences into the candidate specification. A bug fix can refer to an
   existing rule. Preserve IDs. Distinguish an open question from a promise.
4. Implement and check the agreed result. Update usage, operations, examples,
   code links, the affected assessments and reader navigation. A changed
   input invalidates prior evidence until reviewed. Preserve unverified
   outcomes visibly, even when other tests pass.
5. Before closing, compare the change proposal line by line with the current
   product. Incorporate every accepted requirement, decision, constraint and
   exception. Remove obsolete wording. Keep rejected alternatives and old
   review findings in the tracker. Validate with the project alone. Future
   deletion of the tracker must leave all product facts and evidence intact.
   Cleanup of historical records is a separate action.

## Markdown sources

Bind these paths in docs/handbooks/documentation.toml, relative to the project.

```toml
[documentation]
index = "docs/README.md"
specification = "docs/SPECIFICATION.md"
assessments = "docs/VERIFICATION.md"
```

- [SPECIFICATION.md](../templates/SPECIFICATION.md) is one self-contained
  document. State purpose, terms, roles, boundaries, nonfunctional constraints,
  interactions and failure behavior. Keep the decision, reason and consequence
  together under `## Architecture decisions`. Under `## Functional specification`
  give each capability a level-three heading with a stable anchor. Use a
  three-column table of unique rule ID, initial state and action, expected
  result. Expand abbreviations and include examples needed to understand
  the contract. Under `## Open decisions` list unresolved IDs and questions.
  Once settled, incorporate the decision and applicable rule, then remove
  its open row. The specification remains understandable without links.
- [VERIFICATION.md](../templates/VERIFICATION.md) holds the current functional
  assessment. Under `## Assessments` use the same level-three anchors and
  five columns. Assign each independent outcome a stable RULE-01/suffix ID,
  status, summary, one project-local evidence link and any limitation or next
  check. Complete and Partial require evidence. Partial, Missing and Unassessed
  need a concrete remaining check. Prefix a blocking gap with `Critical · `.
  Cite a test, assertion, reproducible procedure or maintained measurement.
  Capture environment, observation and limits when a result depends on them.
  Raw logs, development reviews and historical tickets are disposable.
- Link both pages from the index. In the [owning chapter](layout.md), link
  directly to the applicable anchors. Maintain one `Verification by rule`
  table mapping rules to code and tests. Keep requirements in the specification.
  Keep outcome status in the assessment. Preserve marked usage and operations
  sections for readers.

## Functional descriptions

Introduce every capability under its level-three heading, before its rule
table. Start from the reader's goal. In a library the reader may be the
developer of a consuming application. In an application describe the person
trying to complete a task. Write in the product language, using one or more
short paragraphs of ordinary Markdown prose. A bold title alone is insufficient.

- Name the actor, need and useful result. Show a realistic starting situation,
  action and consequence. Explain what happens to the user's data or work.
- Describe where responsibility passes to another capability or person.
  Include a relevant prerequisite, exception, failure or limit. For a broad
  module, group related tasks and explain how a consumer chooses among them.
- Use the rules below for precise, testable cases. Keep procedure, source
  locations and assessment status in their own views. Explain rule and
  outcome IDs once in the specification. Keep anchors and IDs stable.
- Where several capabilities serve one goal, give a short path through
  their sections. Keep the account readable without external material.
  See the [CSV example](../templates/SPECIFICATION.md#export).

Verification checks for prose before each group's first table. Review the
meaning separately. Walk through the scenario and a boundary case against
the rules, user instructions and evidence. A tested example alone cannot
justify a general guarantee. Mark unresolved behavior explicitly. When a
change affects the goal or scope, revise the description with the rules.
A wording clarification alone does not require a new ID or outcome.

## Finding tests by rule ID

Follow the [test linking convention](test-links.md). Put IDs on checks that exercise
the rule. Keep the assessment connected to the check for that specific outcome.

## Handbooks

For applications follow [continuous handbooks](handbooks.md). For libraries
create a Markdown reading path for each audience. Use descriptive ordered
links to existing sections under `## Chapters` and optionally `## Appendix`.
Each numbered item links once to a marked heading. Link the handbook pages
from the product index. Use the existing player outline format for player
tasks. Place its appendix in the Markdown page too. Read the entire
specification and assessment directly. The index serves as the internal map.

For validation and optional [HTML previews](editions.md) bind each role in
editions.toml using e.g. `contents = "docs/handbooks/developer.md"` instead
of a second list of section IDs. Use `chapters = ["docs/SPECIFICATION.md"]`
for the specification edition. Run [verification](commands.md) without
`--outcomes`, `--tickets` or `--journal` for the standalone check. HTML is
an optional output. Keep it outside the documentation sources.

Projects migrating from split rule tables and JSON can continue to use
the legacy inputs until ready. Move each rule exactly once, reconcile every
outcome and convert external evidence to local checks before enabling both
settings. Never overwrite historical assessments to make a review appear fresh.
