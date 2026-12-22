# Choosing local HTML editions

For applications see [continuous handbooks](handbooks.md). Markdown handbooks work directly in a checkout. The HTML options below are optional. For a role with a contents page, replace sections and appendix arrays with one contents path. See the [product workflow](product.md).

The default `internal` edition contains all indexed Markdown and review
blockers. Keep it private. Add the following to the project settings
before resolving a fresh snapshot and verifying the sources.

```toml
[documentation]
language = "en"
handbooks = "docs/handbooks/editions.toml"

[build]
editions = ["internal", "user", "integration", "operator", "developer", "specification", "coverage"]
```

Adapt [the handbook template](../templates/editions.toml) at the bound
path. Keep one table per enabled role or specification. Each table needs
a title. Its optional `lang` overrides the project language for navigation.
English and German are supported. Existing chapter text remains unchanged.
The preview marks the source language if the navigation uses another.

| Edition | Selection in reading order |
| --- | --- |
| user | Task sections marked for user |
| integration | Task sections marked for developer |
| operator | Procedure or troubleshooting sections marked for operator |
| developer | Implementation sections marked for developer |
| specification | Each project-relative rule chapter exactly once |
| coverage | Reviewed outcomes, evidence links and proposed checks according to the presentation profile |

For role books, use marker IDs in `sections`. An optional `appendix` may
include examples, references and troubleshooting for that audience. Only
the content until the next heading is included. A relation to a rule
does not select a section. A selected heading becomes an internal link.
Authorize additional marked destinations individually in `link_only`.
List exact unmarked local targets, including fragments, in `references`.
These links leave the book. Check the audience and rights of each target.

For an existing `player` edition, retain the project's `player_edition`
binding instead of adding a handbook table. Its contents link points to
the ordered list under the guide heading. Mark selected tasks for players.
Keep additional marked targets in the player's `link_only` list and
review any permitted non-Markdown assets in `player_assets`.

Open outputs from their original directory so local evidence links resolve.
Use a fresh directory for a different selection or to preserve manual changes.
