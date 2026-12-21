## Engineering and documentation

Resolve shared paths from the workspace root. Use Matt Pocock’s skills for
specifications, tickets, implementation and review. Use Konrad Neitzel’s
Documentation plugin for the evidence and current product documentation.

For every implementation request, including a small change from chat, follow
the [ticket workflow](docs/agents/issue-tracker.md) without waiting for a
separate documentation request. Start `documentation:document-ticket` before
the first code or test edit. Record checks as you work.

- When taking over an existing product, use `documentation:baseline-product-docs`
  to inventory it or resume its plan. Keep unanswered decisions visible.
- For a change, use `documentation:maintain-product-docs` to find affected
  chapters. Edit the sources and use `documentation:verify-documentation`
  to check the evidence against the final changes.
- For configured handbooks use `documentation:build-documentation` to preview
  affected editions locally. For integration across tickets or repositories
  use `documentation:document-changes` with the actual Git ranges.

Hand back links to the ticket, review and updated chapters. Include unresolved
questions and blocked checks. Keep raw journals and generated books local.
Commits, pushes and publication require separate authorization.
