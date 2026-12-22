# Table export

A user saves a table to a CSV file. Column names come from the input schema.

## Architecture decisions

| Boundary | Decision | Consequence |
| --- | --- | --- |
| Parser and writer | Pass the schema before the rows. | The writer can emit the header even when there are no records. |

## Functional specification

Each rule has a stable ID within this product. In EXP-01, EXP identifies
export and 01 identifies a requirement. An assessment such as EXP-01/header
checks one observable effect of that requirement.

### Export

An analyst sends the results of a query to a colleague who opens them in
a spreadsheet. The analyst selects a writable CSV file. The reader supplies
the column names to the writer so the recipient can identify the fields
even when the query returned no matches.

A table with known columns and no rows is a valid result. It is different
from a failed export, where the recipient cannot rely on having a file.

| ID | Starting state and action | Observable result |
| --- | --- | --- |
| EXP-01 | Export a table with columns and zero rows. | The CSV contains a header, with no records. |
