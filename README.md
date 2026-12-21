# Konrad Neitzel Skills

**Documentation** helps developers answer two questions. What changed in a
ticket, and which claims about the product still match what it does?

Install the six workflows together. They work with a single Git project or
several independent checkouts. You do not need a particular issue tracker,
another plugin or a hosted documentation service.

## Choose a starting point

- **Changing an export?** Start with `document-ticket` before editing the first
  test. Compare the failing and passing runs, then use `maintain-product-docs`
  to find affected chapters. Use `document-changes` for the integrated range.
- **Taking over an existing product?** Run `baseline-product-docs` in inventory
  mode. Choose one capability to document. Use `verify-documentation` to check
  the assertions and `build-documentation` to preview the handbook.

Follow the [CSV walkthrough](examples/documentation/README.md) to try both
paths without installing a client. The example deliberately leaves a claim
about encoding unverified. Keep these reports local.

## Install from a trusted checkout

Use Python 3.11 or later and Git. Install Pandoc 3 for Markdown analysis
and HTML. The [optional Java checks](plugins/documentation/references/java.md)
have their own requirements. The plugin installs no dependencies.

For Codex CLI, substitute the absolute directory containing this README.

```sh
codex plugin marketplace add "/path/to/skills"
codex plugin add documentation@kneitzel
codex plugin list --json
```

In Claude Code use the following commands.

```text
/plugin marketplace add /path/to/skills
/plugin install documentation@kneitzel
/reload-plugins
```

In a fresh session try `$documentation:document-ticket` in Codex or
`/documentation:maintain-product-docs` in Claude Code. Each client prefixes
the six skill names with `documentation:`. Check the [plugin guide](plugins/documentation/README.md)
for invocation, outputs and failure handling. Avoid installing separate
copies of the six skills alongside the plugin.

Once the catalog is available on GitHub, the marketplace source can be
`kneitzel/skills` in place of the local path. Check which revision contains
the catalog before using that source.

## Update, remove or return to an earlier version

Keep the previous trusted checkout and finish or save open journals first.
Refresh the source checkout or update its Git catalog. Refreshing a catalog
does not establish which version the client loaded. Check the version in the
installed manifest and verify the skill list in a fresh session.

- In Codex CLI use `codex plugin marketplace upgrade kneitzel` for Git sources.
  For a local checkout, repeat `codex plugin add documentation@kneitzel` after
  changing versions. Use `codex plugin remove documentation@kneitzel` to uninstall.
- In Claude Code run `/plugin marketplace update kneitzel` and
  `/plugin update documentation@kneitzel`. Use
  `/plugin uninstall documentation@kneitzel` to remove it. In
  `claude plugin list --json`, check `readFromFolder` and `folderVersion`
  as well as the cached version when working from a local folder.

For rollback remove the installation, remove the catalog registration
(`codex plugin marketplace remove kneitzel` or `/plugin marketplace remove kneitzel`),
and repeat installation from the previous checkout. Keep settings, reports
and journals outside client caches. See the [changelog](plugins/documentation/CHANGELOG.md)
and [contributor checks](CONTRIBUTING.md). Licensed under [MIT](LICENSE).
