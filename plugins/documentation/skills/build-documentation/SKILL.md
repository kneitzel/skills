---
name: build-documentation
description: Maintain linked Markdown handbooks for each reader. Optionally preview verified editions as local HTML.
---

# Build documentation

Follow the [remaining check conventions](../../references/remaining-checks.md). Check that a reader can reach the remaining checks, including environment and release relevance, from the handbook. Keep incomplete outcomes visible in any requested coverage preview.

Read the [product workflow](../../references/product.md). Maintain the role handbooks as ordered links to existing Markdown. Validate the paths, anchors and audiences without building HTML. Stop here for ordinary documentation work. Only follow the HTML preview steps below when requested.

Check that the specification index leads readers from a recognizable task to its [functional description](../../references/product.md#functional-descriptions) before the rule table. Keep that context with the rules in any requested specification preview. Link to the authoritative section from handbooks where useful.

Use fresh verification including any configured [test links](../../references/test-links.md). Check that readers can reach the responsible tests and manual procedures through the assessment page. Keep execution status separate from traceability.

Start with the complete Markdown manual for each application audience. Compare chapter order with the text and check links before any requested export. Keep the existing linked reading paths for libraries.

Follow the [product layout](../../references/layout.md). Inspect grouped chapter navigation and compare the selected sections with each audience. Check duplicate page names and cross-module links in the preview.

1. Read the current index, requested audience, project settings and verified
   outcome report. Follow project rules for release status, rights and links.
   Use [edition bindings](../../references/editions.md) when selecting chapters
   or configuring a handbook. Verify every link-only target before allowing it.
2. Resolve the [suite](../../scripts/suite.py) from the installed skill.
   Replace SUITE with its absolute path. Keep the working directory used
   for verification. Run with the same settings snapshot and a dedicated
   local output directory. Repeat `--edition NAME` to select enabled books.

       python -I SUITE build-documentation --settings SETTINGS --verification CHECKS/verification.json --out BOOKS

3. If the inputs changed, resolve settings again and rerun verification.
   Stop on unavailable tools, edited outputs, missing destinations or
   audience conflicts. Preserve the last successful preview. Correct the
   underlying selection or source instead of approving links in bulk.
4. Open each requested HTML file. Check the first task, next and previous
   navigation, anchors, audience boundaries and a representative cross-link.
   Compare the internal preview's open decisions with the review. Report
   the local paths, missing evidence, unsupported content and limitations.
   A successful preview never publishes or approves a handbook.
