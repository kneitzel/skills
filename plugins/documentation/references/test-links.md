# Find tests by product rule

Use the stable rule ID from the same project's specification. Search for
`EXP-01` in the project to find the rule, its checks and its assessment.
IDs can recur in other checkouts. Keep names descriptive and use the smallest
independently executable check. Add each relevant ID when one check exercises
several rules. Check actual assertions before assigning an ID. Leave unrelated
technical tests untagged. Avoid decorating production code.

## Native test metadata

Use native framework tags when available. For JUnit Jupiter use a literal
method annotation for each rule. For example, with the imports for Test,
Tag and assertEquals in scope, an export test can declare

```java
@Test
@Tag("EXP-01")
void emptyExportKeepsColumnNames() {
    assertEquals("name,age", exportEmptyTable().getFirst());
}
```

Search for the ID in the IDE or select the tag in a JUnit run configuration.
Maven Surefire projects supporting groups can use `./mvnw -Dgroups=EXP-01 test`
in the appropriate module. Check that the expected methods actually ran.
Distinguish failures, skips and missing environments. Run the affected suite too.

## Other automated checks and manual procedures

Place a standalone comment immediately beside the assertion or procedure.
Use the full outcome ID for a specific effect. A bare ID covers the rule.
One line can name multiple IDs separated by spaces. For example

```text
// verifies: EXP-01/header
# verifies: EXP-01
<!-- manual: EXP-01/header -->
```

Use the same convention alongside other frameworks' native labels if an
adapter is unavailable. Manual instructions state the setup, action, platform,
expected observation and limits. Retain the result and gaps in the assessment.

## Enable verification

In the project's documentation TOML choose the applicable fields. For example

```toml
[documentation]
junit_sources = ["src/test/java/**/*.java"]
check_sources = ["scripts/check-export.py", "docs/manual-checks.md"]
```

Use `*/src/test/java/**/*.java` for direct Maven modules. Use narrow, disjoint
patterns that match existing files. Each pattern is relative to the project.
The JUnit option needs JDK 17 or later with support for the project's source syntax. It parses Java
without loading project classes or running tests. It recognizes directly
declared Jupiter Test, ParameterizedTest, RepeatedTest, TestFactory and
TestTemplate methods with literal Tag annotations. Use repeated method
annotations. Class tags, composed annotations, containers and constants are
outside this convention. Non-requirement tags such as `slow` remain available.
The other option reads explicit comment lines only.

For each assessed effect link to the specific test method or marker in a
scanned file. Use a single line inside the method or a range within it.
For manual Markdown evidence link to the heading containing the marker.
A marker for one outcome cannot attest to a sibling. If several checks
apply, link the primary one and keep the others discoverable by ID.

In explicit or hybrid mode, maintain-product-docs with `--changed` follows
declared tests back to the affected product sections. Review deleted tags in
the diff as well. A removed declaration no longer appears in the current files.

Run verify-documentation with fresh settings. See the rule list in
verification.md or `test_links` in verification.json. Unknown IDs, mismatched
evidence and rules without any assigned check block review. A manual-only
rule needs human review. Exercise every claimed effect and review limitations
independently of the mapping. Markers and tags establish discoverability only.
