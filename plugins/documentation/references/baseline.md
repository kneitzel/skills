# Inventory and resume an existing product

Inventory the product specification and per-rule assessments before suggesting chapters. See the [product workflow](product.md).

Use Python 3.11 or newer, Git for checkouts and Pandoc for Markdown. Commands
below assume the current directory is the target repository. Replace
`SUITE` with the absolute path to the plugin's `scripts/suite.py`. Use a fresh
sibling directory for generated files and keep editable files separate.
From a workspace, replace `--repo .` with the checkout path. Input file paths
on the command line resolve against the caller's working directory.

## Start without an index

```text
python -I "SUITE" settings --repo . > ../settings.json
python -I "SUITE" baseline-product-docs --settings ../settings.json --out ../inventory --mode A
```

Open `inventory.md` and `work.md` under the output directory. Copy
`suggested.toml` to `../plan.toml`. A new or empty project can start from
the [synthetic plan](../templates/baseline-plan.toml) instead. Copy it
outside the installation. Keep one stable lowercase ID per capability,
priority 1 (highest) through 9 and a short title. Map real project-relative
paths with forward slashes. Omit unavailable references. For example, a
capability may include the following fields when these files exist.

```toml
sources = ["src/export.py#L1-L5"]
tests = ["tests/test_export.py"]
spec = "docs/export.md#functional-specification"
implementation = "docs/export.md#implementation"
user = "docs/export.md#export-csv"
operations = "docs/export.md#recovery"
verification = "docs/export.md#verification-by-rule"
```

## Discuss one card and continue later

```text
python -I "SUITE" baseline-product-docs --settings ../settings.json --out ../inventory --plan ../plan.toml --mode B
python -I "SUITE" baseline-product-docs --settings ../settings.json --out ../inventory --plan ../plan.toml --mode B --record ../decision.toml
python -I "SUITE" baseline-product-docs --settings ../settings.json --out ../inventory --plan ../plan.toml --mode C --limit 1
```

Between the first and second commands, inspect the first active card in
`work.md`. Copy the matching row of `review-template.toml` to
`../decision.toml`. Preserve its `basis` digest. For the synthetic plan
only, the [guided review](../templates/baseline-review.toml) works after
replacing `CURRENT_BASIS` with that row's digest. For a real review, use
the actual answer, owner, ISO date, evidence summary and unresolved questions.
Keep the five view keys and their machine-readable states unchanged across
languages. A view with a mapped source can be `current`, `partial`,
`unverified` or `stale`. An absent view is `missing`. Explain any
`inapplicable` assessment. Remove a resolved question from the plan, refresh
the digest and record the decision before dropping it from the review.

The third command starts a later session. Omit the limit to assess the
entire pending queue. Keep the original checkout, reviewed plan, output
directory including its hidden manifest, and prior review inputs. Never edit
the generated journal directly. When a source changes, inspect stale views,
rerun and prepare a fresh assessment. Retired IDs retain their history.
A previous journal without a checkout path can be resumed by project name.
Confirm the checkout identity before that first migration. Later runs also
check its absolute path. Keep the journal local.
