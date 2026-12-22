# Diagnose exports

Use a new filename for each attempt to keep the original file available.

## Contents

1. [Check a blank file](#check-a-blank-file)

## Check a blank file
<!-- doc: id=table.check kind=troubleshooting audience=operator -->
<!-- relates: EXP-01 -->

Read the first line in a text editor. If the file contains zero bytes,
confirm the export finished and retry in a writable directory. Record the
column names and file size if the header is still missing.
