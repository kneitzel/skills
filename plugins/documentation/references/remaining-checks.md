# Remaining checks

Separate the overall assessment from the narrower functional evidence. A
passing local test can establish a behavior while platform acceptance remains
partial. A new runner alone establishes no execution result. Record the
tested revision, environment, assertions, skipped checks and remaining risk.
Keep the procedure in the project and temporary run logs in the tracker.

| Kind | Use when the next check needs |
| --- | --- |
| AUTOMATED_TEST | a new or extended repeatable test |
| PLATFORM_TEST | execution on another OS, architecture or packaged runtime |
| DEVICE_TEST | an installed client on a physical target |
| MANUAL_ACCEPTANCE | a person validating the real workflow |
| EXTERNAL_INTEGRATION | a separately operated receiver or service |

In the project's [documentation settings](commands.md) set
`gap_register = "docs/VERIFICATION.md"` under `[documentation]`. It may
point to a separate project Markdown page for split chapters. Add the
following heading outside Assessments. Give each incomplete outcome exactly
one row with nine columns in this order. Use the most specific remaining
kind. Name every outstanding target and the evidence already collected.

```markdown
## Remaining checks

| Outcome | Kind | Functional | Environment | Evidence | Steps | Acceptance | Automation | Release |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EXP-01/header | PLATFORM_TEST | Complete | Windows x64 | CSV fixture passed on Linux | Export empty table | Header only, zero records | automated | review |
```

Functional uses the [assessment states](verification.md). Use Complete only
for a demonstrated functional result whose overall status is Partial.
Automation is `automated` when a runner asserts the whole check, `assisted`
when it needs human interaction or judgement, or `manual`. Release is
`blocking` for an agreed hard gate, `review` for a pending release decision
or `advisory` for an explicitly accepted limitation. Default to review in
the absence of a decision. A blocking entry makes verification return 2.
Existing critical evidence and product blockers still apply. Neither a
review nor an advisory entry grants release approval.

Verify with the usual command. Inspect `remaining_checks` and `check_counts`
in verification.json. Remove a row only after satisfying the acceptance
criteria and updating the assessment. Leave the heading when no checks
remain. Projects without this setting keep the earlier format. Never
contact a live service or take over a user's desktop to close a gap
without authorization and a suitable test environment.
