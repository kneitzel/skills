# Documentation changelog

## 0.3.0 (unreleased)

Use the optional [remaining checks register](references/remaining-checks.md)
to distinguish functional evidence from platform, device, manual, external
and automated checks. Verification reconciles the register with incomplete
outcomes and flags release blockers. Remove the `gap_register` setting
before reverting to an older plugin. The Markdown table may stay in place.

## 0.2.0

[Continuous handbooks](references/handbooks.md) give application readers the
full text in a single Markdown file per role. Set `continuous = true` only
after migrating the source files and changing the bindings. Restore files
and bindings together before switching back to the older plugin.

Enable [test links](references/test-links.md) with project-relative
`junit_sources` or `check_sources` globs. Remove both keys before reverting
to an older plugin. Projects without either option keep their existing behavior.

Start each capability in a central specification with a short functional
description before its rules. Existing central specifications need this prose
under every capability heading before verification. See the [template](templates/SPECIFICATION.md).

The [project workflow](references/product.md) keeps requirements, architecture
decisions, assessments and role navigation in Markdown. Configure specification
and assessments together. Reverify without an external outcome file. Older
split specifications and JSON assessments still work without those options.
For rollback restore the prior source layout, edition bindings and matched
plugin together. Keep the Markdown changes for reconciliation.

All six skills share [module and topic conventions](references/layout.md).
Inventory and impact show chapter locations. Opt into navigation checks with
`documentation.modules` and `documentation.topics`. Refresh settings and verify
again before building. For 0.1.0 remove both keys and regenerate settings.
Existing inputs without these keys continue to work.

## 0.1.0 (unreleased)

Initial portable package of six skills. Install the entire plugin. Use the
bundled Python entry point instead of a workspace-specific launcher. Existing
project TOML files remain valid. Keep the original working directory for live
journals. If a format cannot be resumed, retain the original and export its
evidence with the previous version before starting a new directory.

Each plugin uses semantic versioning. The tag pattern for this plugin is
`documentation-vX.Y.Z`. Record incompatible CLI, settings or journal changes
here with instructions for migration and rollback before releasing.
