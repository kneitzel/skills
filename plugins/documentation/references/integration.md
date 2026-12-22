# Reconcile delivered work

Consolidate accepted requirements and decisions in each project. Keep the historical overview in the external tracker. See the [product workflow](product.md).

Run `document-changes --manifest changes.toml --out reports/integration`.
Add `--settings resolved.json` for language and presentation. Resolve all
paths from the working directory. Use full commit IDs. Replace the illustrative
values in [one checkout](../templates/one.toml) or [two checkouts](../templates/two.toml)
with the actual endpoints. Keep a separate journal and review per checkout.

For example, a feature branch had commits B and C. Main integrated them in
a single commit S on top of A. Compare A to S and keep the B/C review as
linked evidence. B need not be an ancestor of S. Use a parent as the base
only after inspecting what that parent contains.

An added file removed before the end appears in the touched list even when
the endpoint diff is empty. Inspect the commits before calling this a reversal.
Check unrelated work, overlaps, renames and uncommitted changes separately.
