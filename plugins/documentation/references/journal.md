# Ticket evidence with Python 3.11+ and Git

Before implementation compare the requested change with the current product specification. Keep the journal and change proposal outside the product. See the [product workflow](product.md).

Use the [sample ticket](../templates/ticket.md) or an existing local Markdown
file. In these examples replace SUITE with the absolute path to the bundled
`scripts/suite.py`, SETTINGS with a new JSON path and OUT with a dedicated
journal directory. Use ignored output or a path outside the checkout. Use a
separate OUT per ticket and checkout. Keep SETTINGS and OUT out of the plugin.

```text
python -I SUITE settings --repo . > SETTINGS
python -I SUITE document-ticket start OUT --repo . --settings SETTINGS --ticket ticket.md --rule EXP-01 --track export.py
python -I SUITE document-ticket update OUT --check header --expect-failure "missing header" -- python -B test_export.py
python -I SUITE document-ticket update OUT --check header -- python -B test_export.py
python -I SUITE document-ticket update OUT --note findings Standards "Reviewed the project conventions."
python -I SUITE document-ticket update OUT --note findings Spec "Header verified. Encoding still needs evidence."
python -I SUITE document-ticket review OUT
```

Replace the example commands and judgments with reviewed project-specific ones.
Make the correction between the two runs. An expected failure retains the
command's nonzero exit. Inspect the event status and diagnostic before continuing.
Repeat `--rule` and `--track` as needed. Tracked paths are checkout-relative.
For a workspace, use the same project path for both `--repo` arguments.
Keep the original invocation directory when resuming.

To reconstruct a change, add `--base BEFORE --result AFTER` at start using
the appropriate parent and integrated commit. Choose a separate OUT.
For live or historical work, the review links the timeline, rule IDs and
journal. Keep user-edited reports outside OUT before regenerating. When a
format is incompatible, retain the original directory. Use its compatible
plugin to export evidence, then start a separate journal in a new directory.
Record the original journal as prior evidence and mark unobserved checks unknown.
Use the command's `--help` for JUnit evidence, artifacts and assessment options.
