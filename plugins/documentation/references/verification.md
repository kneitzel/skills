# Reviewing outcomes

Use project Markdown by default. The separate JSON format below applies only to legacy checkouts without a configured assessment page. See the [product workflow](product.md).

Each product rule needs an entry under both `Functional specification`
and `Verification by rule`. Use the same rule ID in each table's first
column and at least three columns per table. Check local links and line
numbers. Run Pandoc from your PATH and use a fresh settings snapshot.

Copy the [CSV assessment](../templates/outcomes.json) to a local working
file. Replace the illustrative statements and evidence with reviewed facts.
Paths in assessments resolve from the command's working directory. Use
local files within that directory or the project, optionally with Markdown
anchors or source ranges such as `#L2-L5`. Inspect HTTPS targets separately.

| Status | When to use it |
| --- | --- |
| Complete | The cited check exercises the trigger and asserts the exact outcome at the right time. |
| Partial | The evidence covers a weaker assertion or misses a relevant boundary. |
| Missing | Inspection shows that a trigger or assertion is absent. |
| Unassessed | The evidence is unavailable or has not been evaluated. |

Use a stable ID such as `EXP-01/header` and a summary for each effect.
Include evidence for Complete and Partial. A rule with no reviewed outcomes
appears as `RULE-01/?` and remains unassessed. Unassessed and critical gaps
block approval. Missing noncritical tests can still require follow-up.
Record open product decisions separately. A decided entry requires an owner,
date, reason, disposition, rule, impact and a record link.

The default mode `propose` includes suggested checks. `findings` lists gaps
without suggestions. `report` retains outcomes and blockers only. Exit 0
means no recorded blocker, 2 with fresh reports means review is blocked.
Invalid input produces a diagnostic. Check for argument errors before reading
any old report. Nothing is approved or filed automatically.

Classify [remaining checks](remaining-checks.md) by required environment, automation and release relevance.

## Optional local backlog

Use `--tickets DIR` only after triage. Give each incomplete outcome one
numbered Markdown ticket such as `01-header.md`. Place these fields before
the first second-level heading, using the exact checkout directory name.

```text
Project: Demo
Outcome: EXP-01/encoding
Evidence status: Missing
Status: open
```

Open or claimed tickets retain the current gap status. A complete result
allows resolution after review. Keep its previous gap classification and
reopen it if the problem recurs. The command reads tickets without changing
them. Rerun after edits or additions. The report stores local paths and
hashes, so keep it private.
