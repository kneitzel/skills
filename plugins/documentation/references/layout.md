# One product, one documentation index

Read the [product specification and verification workflow](product.md) first.
Start with the configured index, normally `docs/README.md`. Link each chapter
from there, directly or through another page in that tree. Keep shared
architecture, integration and recovery at product level. Keep the product
README short and point to the index. A checkout can consume another product
without taking ownership of its documentation. Link to a compatible, preferably
versioned, upstream reference. Never depend on an adjacent checkout.

## Choose a chapter owner

- A separately usable library component owns `docs/modules/<name>/README.md`.
  Even a small module starts with that single page. Keep a short introduction,
  first step and relative link in `<source-directory>/README.md`.
- An application uses [continuous handbooks](handbooks.md) by default. A task
  can involve many modules. Give the reader one account of how to complete it.
  The older topics tree remains supported for existing configurations.
- Assign a single home to each fact and stable product-wide rule and section ID.
  Keep the overview, first example and prerequisites, common tasks, functional
  rules, implementation, troubleshooting, verification and related components
  discoverable from each entry. Explain inapplicable views. Review long pages
  when readers must skip unrelated tasks or internal details. For a large library module extract a named detail page when needed. Keep rule tables in the product specification. Link the corresponding section from each chapter.
  Each rule has one specification and one verification row, even across files.
  Never derive IDs from a new path.

## Enforce the layout

In the existing `[documentation]` table of docs/handbooks/documentation.toml
set `modules = "maven"` for all direct, literal root POM modules. For other
builds, profiles, nested reactors or a subset use a reviewed list such as
`modules = ["libraries/parser", "writer"]`. Use distinct final directory names.
Set `topics = true` for application chapters. Omit unused options.
Each enabled directory contains only chapter directories. Put shared pages
outside them. Keep tools and installed dependencies outside the Markdown tree.

Inventory lists candidate destinations and legacy module docs. Inspect other
build manifests manually. Impact lists candidate chapters for changed paths
and keeps unmapped rules visible. Verification and build check the enabled
entry points, source links and reachability of all Markdown from the index.
Review shared dependencies and content coverage manually. For each enabled
[edition](editions.md) select sections deliberately, compare the rendered
tasks with the intended audience and check that internal text stays private.
For enabled module and topic trees, each role build checks that every
primary section marked for that audience is selected or explicitly listed
in link_only. The player guide applies this check to player tasks.
The internal preview groups paths by chapter. Other books retain their own order.

For existing projects inventory first. Reconcile accounts against implementation,
tests, release status and rights before moving text. Update incoming links,
anchors, handbook bindings, assessment plans and downstream references together.
Compare the old and new IDs and outcomes and inspect every affected edition
before deleting obsolete copies. Keep historical evidence tied to its revision.
