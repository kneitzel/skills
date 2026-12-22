# Konrad Neitzel Skills

**Documentation** helps developers answer two questions. What changed in a
ticket, and which claims about the product still match what it does?

I developed these six skills while working with
[Matt Pocock’s skills](https://github.com/mattpocock/skills). They extend
that workflow. When a ticket says “keep the header on an empty CSV export,”
I want the agent to record the test that proves it and update the guide
that tells users what to expect, all in the same change.

**[How I set up my workspace](examples/workspace/README.md)** shows how I
use both collections together. It includes the instructions that make a
plain chat request trigger documentation work, my Markdown ticket workflow
and the settings I use for local reviews and handbooks.

You can also run Documentation independently with one Git project or several
checkouts. The commands work with local files and any issue tracker.

Start with the [project specification, assessment and handbook workflow](plugins/documentation/references/product.md).
For applications use [continuous Markdown handbooks](plugins/documentation/references/handbooks.md).
For libraries follow the [module conventions](plugins/documentation/references/layout.md).

Try the [application example](examples/application/README.md) or the
[two-module example](examples/modular/README.md) with the documented commands.

Classify [remaining checks](plugins/documentation/references/remaining-checks.md) by required environment, automation and release relevance.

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

For the GitHub catalog, use `kneitzel/skills` in place of the local path.
The [workspace example](examples/workspace/README.md#enable-documentation-in-one-workspace)
shows how to limit Codex activation to one workspace.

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
