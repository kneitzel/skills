# Continuous Markdown handbooks

## Choose the structure

Choose by what readers consume. A person using one application needs to
complete a task across its components. A library integrator often wants just
one independently reusable module. A Maven reactor alone says little about
this distinction. Keep [library modules](layout.md) separately addressable.

For applications start at docs/README.md. Write these files beside it in
the project's language. Omit a role only when there is no corresponding
reader. Keep diagrams with the explanation that needs them.

| File | Question to answer |
| --- | --- |
| USER_GUIDE.md | What can I do, in what order, and what should I see? |
| OPERATIONS.md | How do I install, configure, diagnose and recover safely? |
| DEVELOPMENT.md | Where does behavior live and what changes together? |
| SPECIFICATION.md | What behavior and decisions must the product preserve? |
| VERIFICATION.md | What is checked, how strong is the evidence and what is open? |

Give each manual a short introduction and an ordered table of contents.
Arrange chapters by reader goals. Keep the whole procedure under one
descriptive heading and include prerequisites, examples and the result.
Link to the exact recovery or design section when needed. A second summary
should add a choice or explain a boundary. Remove repeated instructions.
Split out a long tutorial, platform reference or independently maintained
format only for a clear reader benefit. Explain the exception in the index.

## Configure and author

Use project-relative paths in docs/handbooks/documentation.toml.

```toml
[documentation]
continuous = true
index = "docs/README.md"
specification = "docs/SPECIFICATION.md"
assessments = "docs/VERIFICATION.md"
handbooks = "docs/handbooks/editions.toml"

[build]
editions = ["internal", "user", "operator", "developer", "specification", "coverage"]
```

In editions.toml set `contents` for each audience to its manual. Keep the
specification in `chapters` as described in the [product workflow](product.md).

```toml
[user]
title = "User guide"
contents = "docs/USER_GUIDE.md"

[operator]
title = "Operations"
contents = "docs/OPERATIONS.md"

[developer]
title = "Development"
contents = "docs/DEVELOPMENT.md"

[specification]
title = "Product specification"
chapters = ["docs/SPECIFICATION.md"]
```

Use one ordered link per marked chapter under **Contents** or **Inhalt**.
For example, the following section is part of USER_GUIDE.md.

```markdown
## Contents

1. [Save an empty table](#save-an-empty-table)

## Save an empty table
<!-- doc: id=export.save kind=task audience=user -->
<!-- relates: EXP-01 -->

Choose **Export** and select a writable file. Check the first line for the
column names even if the table has no data rows.
```

Use `kind=procedure` or `kind=troubleshooting` for operators and
`kind=implementation` for developers. The stable marker survives heading
changes. Update Markdown anchors separately. Add links to supplementary
examples under **Appendix** or **Anhang**. Player editions can retain
their grouped Player guide outline with bold group names and links into
the same book. Keep the appendix separate. Follow [edition rules](editions.md)
for additional destinations in optional previews.

## Move existing chapters

1. Inventory source sections, rule IDs, checks, readers, inbound links and
   source acknowledgements. Decide the authoritative home for each fact.
2. Bring procedures into reading order. Fold short and long versions together
   and check that unique caveats survive. Use stable IDs and unique headings.
   Preserve test links, media paths, language, rights and outstanding gaps.
3. Put implementation and evidence mappings under **Verification by rule**
   in VERIFICATION.md. Keep the assessment groups aligned to the specification.
   Update the index, release and operator instructions, bindings and active
   plans. Redirect old references before removing old files. Historical
   revision links continue to describe their original checkout.
4. Follow the [command guide](commands.md) with fresh settings. Inspect the
   discovered capability count and the rules affected by a test change.
   Verify the manuals without a tracker. Check that the contents lead to
   the actual text in the same file and in the same order. Review every
   deliberate omission. Use the optional build to check export compatibility.

The continuous setting rejects an additional topics tree and primary
chapters outside their manual. Earlier projects using linked contents or
split chapters continue to use their existing configuration until migrated.
