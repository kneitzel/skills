# CSV export

## Functional specification

| ID | Starting state and action | Observable result |
| --- | --- | --- |
| EXP-01 | Export an empty list | The CSV contains a header, with no records. |

## Export a list
<!-- doc: id=export.save kind=task audience=user -->
<!-- relates: EXP-01 -->

Choose **Export** and open the CSV. An empty list still has column names.
If the destination cannot be written, choose another folder and retry.

## Implementation
<!-- doc: id=export.writer kind=implementation audience=developer -->
<!-- relates: EXP-01 -->

The writer emits the header before iterating through rows.

## Verification by rule

| ID | Implementation | Evidence and limitations |
| --- | --- | --- |
| EXP-01 | [Writer](../export.py#L1) | [Empty list](../test_export.py#L1). Encoding remains unassessed. |
