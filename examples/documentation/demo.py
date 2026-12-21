"""Run both synthetic CSV walkthroughs against a local Documentation installation."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tomllib

DEFAULT_PLUGIN = Path(__file__).resolve().parents[2] / "plugins/documentation"
HEADER = 'def export(rows):\n    return "name\\n" + "".join(name + "\\n" for name in rows)\n'
TEST = 'from export import export\n\nif export([]) != "name\\n":\n    raise SystemExit("missing header")\n'


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def read(path):
    return path.read_text(encoding="utf-8")


def load(path):
    return json.loads(path.read_bytes())


def git(repo, *args):
    return subprocess.check_output(
        ["git", "-c", "user.name=Demo", "-c", "user.email=demo@example.invalid",
         "-c", "commit.gpgSign=false", "-c", "core.autocrlf=false", *args],
        cwd=repo, text=True).strip()


def commit(repo, message):
    git(repo, "add", ".")
    git(repo, "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD")


def inventory(run, root, repo):
    """Start with no docs, ask one synthetic question, resume with a second card."""
    plan = root / "plan.toml"
    state = root / "inventory/baseline.json"
    baseline = ("baseline-product-docs", "--settings", "settings.json", "--out", "inventory")
    run(*baseline, "--mode", "A")
    require(not (repo / "docs").exists() and not load(state)["active"], "Inventory edited the project")
    write(plan, '''[[capabilities]]
id = "export"
title = "Leere Tabelle exportieren"
priority = 1
sources = ["export.py"]

[[capabilities]]
id = "encoding"
title = "Zeichencodierung"
priority = 5
questions = ["Wie prüfen wir die Dateibytes?"]
''')
    write(root / "initial-plan.toml", read(plan))
    run(*baseline, "--mode", "B", "--plan", plan)
    require(load(state)["active"] == ["export"], "Expected the first question")
    row = tomllib.loads(read(root / "inventory/review-template.toml"))["reviews"][0]
    row.update(summary="Die Kopfzeile fehlt bei einer leeren Tabelle.", owner="Demo",
               decision="Auch leere Tabellen enthalten die Kopfzeile.", date="2026-12-19")
    write(root / "decision.toml", "[[reviews]]\n" + "".join(
        f"{key} = {json.dumps(value, ensure_ascii=False)}\n" for key, value in row.items()))
    run(*baseline, "--mode", "B", "--plan", plan, "--record", "decision.toml")
    run(*baseline, "--mode", "C", "--plan", plan, "--limit", "1")
    require(load(state)["active"] == ["encoding"], "Expected the remaining question")
    return baseline


def reassess(run, root, baseline):
    """Update the mapping and deliberately leave the independent encoding gap open."""
    def refresh(*args):
        run(*baseline, "--mode", "C", "--plan", "plan.toml", *args)
        return load(root / "inventory/baseline.json")

    state = refresh()
    require(state["capabilities"]["export"]["status"] == "recheck" and state["questions"],
            "The changed source or open question was lost")
    plan = root / "plan.toml"
    write(plan, read(plan).replace('sources = ["export.py"]', '''sources = ["export.py"]
tests = ["test_export.py"]
spec = "docs/export.md#functional-specification"
user = "docs/export.md#export"
verification = "docs/export.md#verification-by-rule"'''))
    refresh()
    row = tomllib.loads(read(root / "inventory/review-template.toml"))["reviews"][0]
    row.update(summary="Die Kopfzeile ist geprüft. Die Zeichencodierung bleibt offen.",
               spec="current", user="current", verification="partial")
    write(root / "recheck.toml", "[[reviews]]\n" + "".join(
        f"{key} = {json.dumps(value, ensure_ascii=False)}\n" for key, value in row.items()))
    state = refresh("--record", "recheck.toml")
    require(state["active"] == ["encoding"] and len(state["history"]["export"]) == 2,
            "Expected the guided decision and the refreshed evidence")


def chapters(repo, de):
    title = "Leere Tabelle exportieren" if de else "Export an empty table"
    result = "Die CSV-Datei enthält nur die Kopfzeile." if de else "The CSV contains only the header."
    action = "Exportiere eine leere Tabelle." if de else "Export an empty table."
    gap = "Die Zeichencodierung ist ungeprüft." if de else "Encoding has not been checked."
    write(repo / "docs/README.md", f"# CSV\n\n[{title}](export.md#export)\n")
    write(repo / "docs/export.md", f"""# CSV

## Functional specification

| ID | {"Aktion" if de else "Action"} | {"Ergebnis" if de else "Result"} |
| --- | --- | --- |
| EXP-01 | {action} | {result} |

## Export
<!-- doc: id=export.save kind=task audience=user -->
<!-- relates: EXP-01 -->

{action} {result} `name`

## Verification by rule

| ID | Code | Test |
| --- | --- | --- |
| EXP-01 | [export.py](../export.py#L1-L2) | [test_export.py](../test_export.py#L3-L4) {gap} |
""")
    # The German project demonstrates an explicit English navigation language.
    write(repo / "docs/roles.toml", '[user]\ntitle = "CSV"\nsections = ["export.save"]\n' +
          ('lang = "en"\n' if de else ''))
    return result


def walkthrough(plugin, output, label, de):
    root = output / label
    repo = root / "project"
    template = plugin / "templates"
    source = repo / "export.py"
    write(source, 'def export(rows):\n    return "".join(name + "\\n" for name in rows)\n')
    git(repo, "init", "-q")
    base = commit(repo, "Start with a headerless CSV writer")

    def run(*args, expected=0):
        proc = subprocess.run([sys.executable, "-I", "-X", "utf8", plugin / "scripts/suite.py", *args],
                              cwd=root, capture_output=True, encoding="utf-8")
        with (root / "commands.jsonl").open("a", encoding="utf-8") as log:
            log.write(json.dumps({"args": list(map(str, args)), "expected": expected,
                                  "actual": proc.returncode, "stderr": proc.stderr}) + "\n")
        require(proc.returncode == expected, f"{args}: {proc.stdout} {proc.stderr}")
        return proc.stdout

    lang = "de" if de else "en"
    write(root / "project.toml", f'[documentation]\nlanguage="{lang}"\nhandbooks="docs/roles.toml"\n'
          '[build]\neditions=["internal","coverage","user"]\n')
    write(root / "settings.json", run("settings", "--repo", "project", "--project", "project.toml"))
    ticket = read(template / "ticket.md")
    if de:
        baseline = inventory(run, root, repo)
        write(root / "spec.md", "# EXP-01\n\n" + tomllib.loads(read(root / "decision.toml"))["reviews"][0]["decision"] + "\n")
        ticket += "\n[Specification](spec.md) · [Decision](decision.toml)\n"
    write(root / "ticket.md", ticket)
    run("document-ticket", "start", "journal", "--repo", "project", "--settings", "settings.json",
        "--ticket", "ticket.md", "--rule", "EXP-01", "--track", "test_export.py", "--track", "export.py")
    write(repo / "test_export.py", TEST)
    check = ("document-ticket", "update", "journal", "--check", "EXP-01/header")
    command = ("--", sys.executable, "-B", "test_export.py")
    run(*check, "--expect-failure", "missing header", *command, expected=1)
    write(source, HEADER)
    result = chapters(repo, de)
    end = commit(repo, "Retain the header and document EXP-01")
    run(*check, *command)
    run("maintain-product-docs", "--settings", "settings.json", "--out", "impact", "--changed", "export.py")
    require("export.save" in load(root / "impact/scope.json")["sections"]["EXP-01"], "Chapter missing")
    if de:
        reassess(run, root, baseline)
    notes = [
        ("findings", "Standards", "No external dependencies. Test and chapter use EXP-01."),
        ("findings", "Spec", "Header verified. File encoding lacks a byte-level check."),
        ("behavior", "EXP-01", result),
        ("decisions", "empty", "Keep the header when there are no rows."),
        ("tests", "header", 'The test compares the entire output with "name\\n".'),
        ("product_documentation", "export.save", "Updated [Export](../project/docs/export.md#export)."),
    ]
    write(root / "notes.json", json.dumps([dict(section=s, id=k, summary=v) for s, k, v in notes]))
    run("document-ticket", "update", "journal", "--notes", "notes.json")
    run("document-ticket", "review", "journal")
    journal = load(root / "journal/journal.json")
    require([e["check"]["status"] for e in journal["events"] if "check" in e]
            == ["expected-failure", "passed"], "Check the actual red and green results")
    require("test_export.py" in journal["events"][-1]["delta"], "Missing new file")
    assessment = load(template / "outcomes.json")
    assessment.pop("decisions", None)
    header, encoding = assessment["outcomes"]
    header.update(evidence="project/test_export.py#L3-L4", summary=result)
    if de:
        encoding.update(summary="Ein Test der UTF-8-Bytes fehlt.",
                        proposal="Einen Namen mit Umlaut exportieren und die UTF-8-Bytes vergleichen.")
    write(root / "outcomes.json", json.dumps(assessment))
    run("verify-documentation", "--settings", "settings.json", "--out", "checks",
        "--journal", "journal/journal.json", "--outcomes", "outcomes.json", expected=2)
    report = load(root / "checks/verification.json")
    require(report["blockers"] == ["EXP-01/encoding · Missing"] and
            report["outcomes"]["EXP-01/header"]["status"] == "Complete", str(report["blockers"]))
    run("build-documentation", "--settings", "settings.json", "--out", "books",
        "--verification", "checks/verification.json")
    internal = read(root / "books/internal.html")
    user = read(root / "books/user.html")
    require(f'lang="{lang}"' in internal and "EXP-01/encoding" in internal, "Missing internal blocker")
    require(result in user and "EXP-01/encoding" not in user and "test_export.py" not in user,
            "The public task must contain the reviewed instruction only")
    require('lang="en"' in user and ("Source language of chapters: German" in user) == de,
            "Edition language override was lost")
    require(read(source) == HEADER and read(repo / "test_export.py") == TEST, "Source changed")
    if de:
        write(root / "handoff.md", "[Spec](spec.md) · [Ticket](ticket.md) · [Evidence](journal/timeline.md)"
              " · [Standards and Spec review](journal/review.md) · [Open proof](checks/verification.md)\n")
    return f'''[[projects]]
repo = "{label}/project"
base = "{base}"
result = "{end}"
[[projects.tickets]]
id = "EXP-01"
ticket = "{label}/ticket.md"
report = "{label}/journal/review.md"
base = "{base}"
result = "{end}"
risks = ["EXP-01/encoding"]
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plugin", type=Path, default=DEFAULT_PLUGIN)
    parser.add_argument("--out", type=Path, required=True, help="New directory for all synthetic data")
    args = parser.parse_args()
    plugin, output = args.plugin.resolve(), args.out.resolve()
    if not (plugin / "scripts/suite.py").is_file() or output.is_relative_to(plugin):
        parser.error("Choose a plugin root and a separate output directory")
    output.mkdir(parents=True, exist_ok=False)
    one = walkthrough(plugin, output, "local", False)
    two = walkthrough(plugin, output, "handoff", True)
    write(output / "integration.toml", one + "\n" + two)
    subprocess.run([sys.executable, "-I", "-X", "utf8", plugin / "scripts/suite.py", "document-changes",
                    "--manifest", "integration.toml", "--out", "integration"], cwd=output, check=True)
    changes = load(output / "integration/changes.json")
    require(len(changes) == 2 and all("test_export.py" in item["groups"]["Net change"]
                                     for item in changes), "Incomplete integration")
    print("Both CSV exports passed. Both encoding checks remain missing.")
    print(output / "integration/changes.md")


if __name__ == "__main__":
    main()
