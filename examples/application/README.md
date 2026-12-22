# Export a table

Start at the [documentation index](docs/README.md). This fictional application
has one rule and two steps for the same reader. Each manual includes its own
table of contents and the corresponding text. The missing test is deliberate.

From the skills repository, use Python 3.14 and Pandoc to check the example.
The output goes to a new temporary directory.

```sh
out=$(mktemp -d)
cli=plugins/documentation/scripts/suite.py
python3 "$cli" settings --repo examples/application > "$out/settings.json"
python3 "$cli" verify-documentation --settings "$out/settings.json" --out "$out/check"
python3 "$cli" build-documentation --settings "$out/settings.json" \
  --verification "$out/check/verification.json" --out "$out/books"
```

Expect one rule and a missing assessment. To practise updating this example,
add an executable test of the header and record the result in the assessment.
A successful preview alone provides no evidence of export behavior.
