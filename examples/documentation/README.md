# A CSV change from two starting points

Use Python 3.11+, Git and Pandoc. Run the following from the repository root.
Choose a **new** output directory. The script creates and commits files only
inside two disposable local Git repositories under that directory. It does
not install software, contact a remote or require any third-party skills.

```sh
python -I examples/documentation/demo.py --out output/csv-demo
```

To test an installed plugin, run the script by absolute path from any
directory and supply `--plugin "/path/to/documentation"` pointing to the
folder containing `scripts/suite.py`. Only the demo's output directory needs
to be writable. The script refuses to reuse an existing directory. Retain the
directory structure so that links from the generated reports keep working.
Review local reports before sharing them. Journals can contain machine paths.

## Start with a local ticket

Open `local/ticket.md`. The English example begins with the
[installed ticket template](../../plugins/documentation/templates/ticket.md).
The journal starts before the first test file exists. In
`local/journal/timeline.md`, the first check captures an expected failure for
an empty CSV. The next run passes after the writer emits a header. Review
`local/journal/review.md` for the newly added file and the two findings
**Standards** and **Spec**. The first run belongs to an earlier revision.

`local/impact/impact.md` identifies the updated task `export.save` for
`EXP-01`. Follow its links to the rule and the test. The assertion compares
the entire string with `name\n`. This proves the empty-table header. It says
nothing about how an application encodes a non-ASCII name as bytes.

## Start with an existing product

The second repository starts with Python source and no documentation.
The German example demonstrates a file-based handoff compatible with
[Matt Pocock's engineering skills](https://github.com/mattpocock/skills).
The demo supplies its own fictional decision. In a real guided session,
wait for the product owner's answer.

1. Mode A inventories the project without creating chapters. Compare
   `handoff/inventory/suggested.toml` with the reviewed
   `handoff/initial-plan.toml`. The two planned capabilities separate
   the header decision from the encoding question.
2. Mode B records one decision in `handoff/decision.toml`. The example passes
   the resulting specification and ticket to the implementation via files.
   It repeats the same failing check, fix and passing check as the local flow.
3. Mode C resumes the queue. The changed writer triggers a recheck. The
   updated `handoff/plan.toml` binds the first chapter and test. The new
   assessment in `handoff/recheck.toml` preserves the prior decision in
   `handoff/inventory/baseline.json`. Read `handoff/inventory/work.md` for
   the remaining encoding question. Follow `handoff/handoff.md` to the review.

## Inspect the results

| In either example directory | Expected observation |
| --- | --- |
| `checks/verification.md` | `EXP-01/header` is Complete. `EXP-01/encoding` is Missing and blocks approval. |
| `books/internal.html` | The chapter and the encoding blocker are visible. |
| `books/user.html` | The user task explains the header. Internal tests and blockers stay out. The second book keeps German prose, uses English navigation and labels the source language. |
| `books/coverage.html` | The two outcomes are assessed separately. |
| `commands.jsonl` | Actual CLI arguments and exit codes. The expected failing test returns 1 and verification returns 2 for the known blocker. Other commands return 0. |

Open `integration/changes.md` at the output root to compare both committed
ranges, each linked to its own ticket and report. The integration step can
also be run from that directory with the installed command
`document-changes --manifest integration.toml --out integration`.
The example exits successfully only if its checks match the observations.
That result does not authorize a release.
