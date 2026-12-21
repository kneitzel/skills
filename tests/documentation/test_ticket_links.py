"""Exercise local gap ticket reconciliation through the installed documentation CLI."""
import hashlib
import sys
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

CLI = [sys.executable, "-I", Path(__file__).resolve().parents[2] / "plugins/documentation/scripts/suite.py"]


class GapTickets(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        repo = self.root / "Demo"
        (repo / "docs").mkdir(parents=True)
        (repo / "docs/README.md").write_text("""# Demo

## Functional specification

| ID | Action | Result |
| --- | --- | --- |
| PLAY-01 | Press Start | The game begins |

## Verification by rule

| Rule | Code | Check |
| --- | --- | --- |
| PLAY-01 | Start | Observe the first turn |
""")
        project = self.root / "project.toml"
        project.write_text('[build]\neditions=["coverage"]\n')
        self.settings = self.root / "settings.json"
        self.settings.write_text(self.cli("settings", "--repo", repo, "--project", project))
        self.issues = self.root / "gap tickets"
        self.issues.mkdir()
        self.ticket = self.issues / "01-start.md"
        self.header = """# Check Start

Project: Demo
Outcome: PLAY-01/S
Evidence status: Partial
Status: open

## Comments

Status: resolved
"""
        self.ticket.write_text(self.header)
        self.assessment = self.root / "outcomes.json"
        self.outcome = dict(id="PLAY-01/S", status="Partial", summary="Starts play",
                            evidence="https://example.invalid/start")
        self.checks = self.root / "checks"
        self.report = self.checks / "verification.json"

    def cli(self, *args, code=0):
        proc = subprocess.run([*CLI, *args], capture_output=True, text=True)
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        return proc.stderr if code == 1 else proc.stdout

    def verify(self, code=0, tickets=True):
        self.assessment.write_text(json.dumps({"outcomes": [self.outcome] if self.outcome else []}))
        args = ["--tickets", self.issues] if tickets else []
        return self.cli("verify-documentation", "--settings", self.settings, "--out", self.checks,
                        "--outcomes", self.assessment, *args, code=code)

    def test_links_are_scoped_read_only_and_optional(self):
        self.ticket.write_text(self.header.replace("Status: open", "Status: claimed  "))
        original = self.ticket.read_bytes()
        (self.issues / "02-other.md").write_text(self.header.replace("Demo", "Other"))
        (self.issues / "03-ordinary.md").write_text("Project: Demo\nStatus: open\n")
        self.verify()
        report = json.loads(self.report.read_text())
        self.assertEqual(report["tickets"], {"PLAY-01/S": str(self.ticket)})
        self.assertEqual(set(report["inputs"]), {str(self.ticket), str(self.assessment)})
        self.assertEqual(report["inputs"][str(self.ticket)], hashlib.sha256(original).hexdigest())
        self.assertIn("[Ticket 01](../gap%20tickets/01-start.md)",
                      (self.checks / "verification.md").read_text())
        self.assertEqual(original, self.ticket.read_bytes())
        self.verify(tickets=False)
        self.assertNotIn("tickets", json.loads(self.report.read_text()))
        self.assertNotIn("[Ticket", (self.checks / "verification.md").read_text())

    def test_invalid_headers_and_cross_project_collisions(self):
        for old, new, error in (
            ("Partial", "Missing", "Expected Evidence status Partial"),
            ("Partial", "Other", "Invalid Evidence status"),
            ("open", "pending", "Invalid Status"),
            ("open", "resolved", "Reopen"),
            ("Demo", "Other", "Missing tickets for Demo"),
            ("PLAY-01/S", "PLAY-01/X", "Unknown outcome PLAY-01/X"),
            ("Status: open", "Status: open\nStatus: open", "Expected one Status"),
            ("Project: Demo", "", "Expected one Project"),
            ("Outcome: PLAY-01/S", "", "Expected one Outcome"),
        ):
            with self.subTest(new=new, error=error):
                self.ticket.write_text(self.header.replace(old, new))
                self.assertIn(error, self.verify(code=1))
        self.assertFalse(self.report.exists())

    def test_duplicate_number_or_outcome(self):
        for name, error in (("02-double.md", "Duplicate ticket for PLAY-01/S"),
                            ("01-double.md", "Duplicate ticket number")):
            extra = self.issues / name
            extra.write_text(self.header)
            self.assertIn(error, self.verify(code=1))
            extra.unlink()

    def test_complete_recheck_then_regression(self):
        self.outcome["status"] = "Complete"
        for state in ("open", "claimed", "resolved"):
            self.ticket.write_text(self.header.replace("open", state))
            self.verify()
            self.assertEqual(json.loads(self.report.read_text())["tickets"]["PLAY-01/S"], str(self.ticket))
        self.outcome["status"] = "Partial"
        self.assertIn("Reopen", self.verify(code=1))
        self.ticket.unlink()
        self.outcome["status"] = "Complete"
        self.verify()
        self.assertEqual(json.loads(self.report.read_text())["tickets"], {})

    def test_unassessed_placeholder_remains_blocking(self):
        self.outcome = None
        self.ticket.write_text(self.header.replace("PLAY-01/S", "PLAY-01/?").replace("Partial", "Unassessed"))
        self.verify(code=2)
        report = json.loads(self.report.read_text())
        self.assertIn("PLAY-01/?", report["tickets"])
        self.assertTrue(report["blockers"])

    def test_changed_or_removed_ticket_invalidates_build(self):
        self.verify()
        args = ("build-documentation", "--settings", self.settings, "--out", self.root / "book",
                "--verification", self.report)
        self.cli(*args)
        self.assertIn('href="../gap%20tickets/01-start.md">Ticket 01</a>',
                      (self.root / "book/coverage.html").read_text())
        self.ticket.write_text(self.header + "New assessment\n")
        self.assertIn("Reverify", self.cli(*args, code=1))
        self.verify()
        self.cli(*args)
        self.ticket.unlink()
        self.assertIn("01-start.md", self.cli(*args, code=1))
        self.ticket.write_text(self.header)
        self.verify()
        self.cli(*args)
        self.assertEqual(self.ticket.read_text(), self.header)


if __name__ == "__main__":
    unittest.main()
