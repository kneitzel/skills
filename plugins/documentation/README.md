# Documentation

Start in a Git checkout. Ask the agent to inventory existing behavior or
supply a ticket and ask for a journal before the first change.

| Skill | Input | Result |
| --- | --- | --- |
| [baseline-product-docs](skills/baseline-product-docs/SKILL.md) | Source and optional plan | Inventory, next card and resumable decisions |
| [document-ticket](skills/document-ticket/SKILL.md) | Ticket, rule and checkout | Journal, timeline and review |
| [maintain-product-docs](skills/maintain-product-docs/SKILL.md) | Rule IDs or changed paths | Affected chapters and unmapped changes |
| [verify-documentation](skills/verify-documentation/SKILL.md) | Chapters, outcomes and optional evidence tickets | Findings and bound verification inputs |
| [document-changes](skills/document-changes/SKILL.md) | One or more Git ranges with ticket reports | Overlaps, reversals to inspect and unassigned paths |
| [build-documentation](skills/build-documentation/SKILL.md) | Verified inputs and audience choices | Local HTML editions |

Use the [command guide](references/commands.md) for manual operation. Review
the underlying assertions and sources before accepting a claim. A generated
preview is never an approval. Keep evidence private. A client may send
context to its model provider according to its own configuration.

Start with the [project specification, assessment and handbook workflow](references/product.md).
For libraries and applications see the [module and topic conventions](references/layout.md).

[Link tests to requirements](references/test-links.md) to find JUnit methods,
other automated checks and manual procedures by stable ID. Verification
reports missing mappings separately from the assessed results.

Classify [remaining checks](references/remaining-checks.md) by required environment, automation and release relevance.

## Choosing the documentation structure

Use [continuous handbooks](references/handbooks.md) for applications.
The reader can start at the first page and follow the task in the same file.
For libraries use [module chapters](references/layout.md) with a shared
specification and verification. Both forms use the same commands and markers.

## Local clients

After registering the catalog, use `codex plugin add documentation@kneitzel`
or `/plugin install documentation@kneitzel` in Claude Code. Open a new
session and try `$documentation:document-ticket` in Codex or
`/documentation:maintain-product-docs` in Claude Code. The rest of the
workflow names use the same prefix. Check the loaded version after updating.
