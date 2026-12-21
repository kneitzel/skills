"""Public CLI checks for the reviewed CSV example."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

PLUGIN = Path(__file__).resolve().parents[2] / "plugins/documentation"


class Verification(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.repo = self.root / "example project"
        docs = self.repo / "docs"
        docs.mkdir(parents=True)
        (docs / "README.md").write_text("""# CSV

## Functional specification

| ID | Action | Result |
| --- | --- | --- |
| EXP-01 | Export | Write UTF-8 data with a header |
| EXP-02 | Cancel | No pending write |
| EXP-03 | Retry | Resume |

## Verification by rule

| Rule | Code | Check |
| --- | --- | --- |
| EXP-01 | Export | [Header](../test_export.py#L1) |
| EXP-02 | Cancel | Check the queue |
| EXP-03 | Retry | Pending |
""")
        self.test_file = self.repo / "test_export.py"
        self.test_file.write_text('assert export([]) == b"name\\n"\nassert not queued()\n')
        self.assessment = json.loads((PLUGIN / "templates/outcomes.json").read_text())
        self.assessment["outcomes"].append(dict(id="EXP-02/cancel", status="Partial",
            summary="The queue is empty immediately, but there is no delayed check.",
            evidence="test_export.py#L2"))
        self.out = self.root / "reports"
        self.settings = self.root / "settings.json"
        self.project = self.root / "example.toml"
        self.project.write_text('[documentation]\nlanguage="de"\n')
        self.settings.write_text(self.cli("settings", "--repo", ".", "--project", self.project))

    def cli(self, *args, code=0):
        proc = subprocess.run([sys.executable, "-I", PLUGIN / "scripts/suite.py", *args],
                              cwd=self.repo, text=True, capture_output=True)
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        return proc.stderr if code == 1 else proc.stdout

    def verify(self, code=2):
        data = self.root / "assessment.json"
        data.write_text(json.dumps(self.assessment))
        return self.cli("verify-documentation", "--settings", self.settings, "--out", self.out,
                        "--outcomes", data, code=code)

    def test_csv_outcomes_and_decision(self):
        self.verify()
        report = json.loads((self.out / "verification.json").read_text(encoding="utf-8"))
        text = (self.out / "verification.md").read_text(encoding="utf-8")
        self.assertIn("Dokumentationsprüfung", text)
        self.assertEqual(report["counts"], dict(Complete=1, Missing=1, Partial=1, Unassessed=1))
        self.assertIn(str(self.test_file), report["inputs"])
        self.assertEqual(set(report["blockers"]), {"EXP-01/encoding · Missing",
                                                   "EXP-03/? · Unassessed", "Offene Produktentscheidung empty-name"})
        for key, item in report["outcomes"].items():
            self.assertIn(f"## {key} · {item['status']}", text)
            self.assertIn(item["summary"], text)
        self.assertNotIn("tickets", report)

    def test_bad_evidence_does_not_create_reports(self):
        header = self.assessment["outcomes"][0]
        for target in ("test_export.py#L3", "docs/README.md#nonexistent", ""):
            with self.subTest(target=target):
                header["evidence"] = target
                self.verify(code=1)
                self.assertFalse(self.out.exists())

    def test_changed_evidence_changes_input_digest(self):
        self.verify()
        before = (self.out / "verification.json").read_bytes()
        self.test_file.write_text("assert False\nassert False\n")
        self.verify()
        after = (self.out / "verification.json").read_bytes()
        self.assertNotEqual(json.loads(before)["inputs"], json.loads(after)["inputs"])
