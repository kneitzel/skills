# Documentation changelog

## 0.1.0 (unreleased)

Initial portable package of six skills. Install the entire plugin. Use the
bundled Python entry point instead of a workspace-specific launcher. Existing
project TOML files remain valid. Keep the original working directory for live
journals. If a format cannot be resumed, retain the original and export its
evidence with the previous version before starting a new directory.

Each plugin uses semantic versioning. The tag pattern for this plugin is
`documentation-vX.Y.Z`. Record incompatible CLI, settings or journal changes
here with instructions for migration and rollback before releasing.
