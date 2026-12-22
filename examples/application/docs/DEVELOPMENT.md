# CSV writer

The query supplies column names and a stream of rows.

## Contents

1. [Output order](#output-order)

## Output order
<!-- doc: id=table.writer kind=implementation audience=developer -->
<!-- relates: EXP-01 -->

Write column names from the schema before iterating the rows. Testing the
first row for column names would lose the header for an empty result.
