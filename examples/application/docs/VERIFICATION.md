# Verification

[Specification](SPECIFICATION.md#export)

## Assessments

### Export

| Outcome | Status | Observable effect | Evidence | Scope or remaining check |
| --- | --- | --- | --- | --- |
| EXP-01/header | Missing | Writes one header without rows. | — | Check the encoded file for a header and zero data records. |

## Verification by rule

### Export checks

| ID | Component | Check |
| --- | --- | --- |
| EXP-01 | [Writer](DEVELOPMENT.md#output-order) | Missing. Compare the parsed file with the selected columns and count the rows. |
