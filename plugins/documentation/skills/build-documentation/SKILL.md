---
name: build-documentation
description: Preview verified documentation as local HTML, including internal, user, integration, operator, developer, specification, coverage and existing player editions.
---

# Build documentation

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
