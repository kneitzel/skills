# Local Markdown tracker

Start from the workspace root even when working in a project checkout.
Keep one directory per effort in `docs/issues/YYYY-MM-DD-short-description/`.
Use the date the effort began. Reuse an existing effort when continuing work.

## Before editing

1. Find the relevant ticket. For a direct request without one, create
   `issues/NN-slug.md` inside the effort, using the next number from 01.
   Put the expected behavior and observable acceptance criteria in the ticket.
   When workflows share a requirement, use `to-spec` for `spec.md` in the
   effort and `to-tickets` for the individual changes. Link the spec.
2. Keep triage separate from progress. Use `Triage: ready-for-agent` for
   agreed agent-ready work, `Category: bug` or `Category: enhancement` and
   `Status: open`. Respect `Blocked by:` ticket numbers and existing claims.
   For an open, unblocked and unclaimed ticket, set `Status: claimed` and
   `Assignee:` before editing. Record open product decisions separately.
3. Start a journal per affected checkout using the ticket and stable rule IDs.
   Include planned files. Keep the generated settings and raw journals in an
   ignored output directory, separate from the durable ticket.

## During the change

Record the starting revision, decisions, checks, results and limitations.
Inspect what each assertion actually proves. Follow the rule across all
affected clients. Update user steps, operational instructions, specification,
implementation references and verification rows as applicable. When a chapter
stays unchanged, record why. Recheck after further edits.

## Before handing back the work

Write a durable review in the effort, for example `reviews/01.md`. Include
the compared revision and local changes, checks, evidence links and remaining
gaps. Separate **Standards** findings from **Spec** findings. Review internal
and user editions separately when the project defines them.

Under `## Answer` in the ticket, summarize the result and link the review
and chapters. Update the effort index if present. Resolve the ticket only
when its acceptance criteria hold. Report unverified claims explicitly.
