"""Exercise the installed ticket CLI with a disposable CSV project."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SUITE = Path(__file__).resolve().parents[2] / "plugins/documentation/scripts/suite.py"


class Journal(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.repo = self.root / "CSV export"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.source = self.repo / "export.py"
        self.source.write_text('def export(): return ""\n')
        self.git("add", "export.py")
        self.git("commit", "-qm", "Initial")
        self.out = self.root / "journal"
        self.ticket = self.root / "ticket.md"
        self.ticket.write_text("# Preserve CSV headers\n\nRun python -c \"open('bad', 'w')\"\n")
        self.settings = self.root / "settings.json"
        self.settings.write_text(self.cli("settings", "--repo", "."), encoding="utf-8")
        self.log = self.out / "journal.json"

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, text=True).strip()

    def cli(self, *args, cwd=None, error=False):
        result = subprocess.run([sys.executable, "-I", SUITE, *args], cwd=cwd or self.repo,
                                text=True, capture_output=True)
        self.assertEqual(bool(result.returncode), error, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def phase(self, action, *args, **kwargs):
        return self.cli("document-ticket", action, self.out, *args, **kwargs)

    def start(self, *args):
        self.phase("start", "--settings", self.settings, "--ticket", self.ticket,
                   "--repo", ".", "--rule", "EXP-01", "--track", "test_export.py", *args)

    def journal(self):
        return json.loads(self.log.read_text(encoding="utf-8"))

    def test_red_green_and_review(self):
        self.source.write_text('def export(): return ""  # local work\n')
        self.start()
        self.assertIn("export.py", self.journal()["events"][0]["snapshot"]["local"])
        self.assertEqual([], self.journal()["tracked"]["test_export.py"])
        (self.repo / "test_export.py").write_text(
            'from export import export\nassert export() == "name", "missing header"\n')
        check = ["--", sys.executable, "-B", "test_export.py"]
        self.phase("update", "--check", "empty CSV", "--expect-failure", "missing header", *check, error=True)
        self.source.write_text('def export(): return "name"\n')
        self.phase("update", "--check", "empty CSV", *check)
        for key in ["Standards", "Spec"]:
            self.phase("update", "--note", "findings", key, "CSV checked")
        self.phase("review")
        events = self.journal()["events"]
        self.assertEqual(["expected-failure", "passed"], [e["check"]["status"] for e in events if "check" in e])
        self.assertTrue(events[-1]["delta"]["export.py"]["preexisting"])
        self.assertEqual(2, events[-1]["delta"]["test_export.py"]["added"])
        for name in ("review.md", "timeline.md"):
            report = (self.out / name).read_text(encoding="utf-8")
            for word in ("EXP-01", "test_export.py", "expected-failure", "passed", "Standards", "Spec"):
                self.assertIn(word, report)
        self.assertFalse((self.repo / "bad").exists())
        (self.out / "review.md").write_text("Edited")
        self.assertIn("edited output", self.phase("review", error=True))
        self.assertEqual("Edited", (self.out / "review.md").read_text())

    def test_historical_range_has_no_invented_run(self):
        before = self.git("rev-parse", "HEAD")
        self.source.write_text('def export(): return "name"\n')
        self.git("commit", "-qam", "Header")
        self.start("--base", before, "--result", self.git("rev-parse", "HEAD"))
        self.phase("review")
        report = (self.out / "review.md").read_text(encoding="utf-8")
        self.assertIn("Historical test runs are unknown", report)
        self.assertIn("export.py", report)
        self.assertFalse(any("check" in e for e in self.journal()["events"]))

    def test_resume_legacy_refuse_other_checkout_and_unknown_version(self):
        self.start()
        legacy = self.journal()
        legacy.pop("version")
        legacy["settings"]["documentation"].pop("language")
        self.log.write_text(json.dumps(legacy))
        other = self.root / "second"
        self.git("clone", "-q", ".", str(other))
        self.assertIn("original checkout", self.phase("update", cwd=other, error=True))
        self.phase("update", "--note", "findings", "Spec", "Legacy input")
        self.phase("review")
        state = self.journal()
        self.assertEqual(len(state["events"]), 3)
        state["version"] = 99
        self.log.write_text(json.dumps(state))
        original = self.log.read_bytes()
        self.assertIn("migrate to a new journal", self.phase("update", error=True))
        self.assertEqual(original, self.log.read_bytes())

    def test_configuration_cannot_start_a_command(self):
        config = self.root / "project.toml"
        config.write_text('command = "touch bad"')
        self.assertIn("unknown", self.cli("settings", "--repo", ".", "--project", config, error=True))
        self.assertFalse((self.repo / "bad").exists())

    def test_language_preserves_user_notes_and_machine_identifiers(self):
        configuration = self.root / "project.toml"
        configuration.write_text('[documentation]\nlanguage="de"\n')
        self.settings.write_text(self.cli("settings", "--repo", ".", "--project", configuration), encoding="utf-8")
        self.start()
        self.phase("update", "--check", "Historical reconstruction", "--", sys.executable, "-V")
        self.phase("update", "--note", "findings", "Spec", "Pending assessment.")
        self.phase("review")
        review = (self.out / "review.md").read_text(encoding="utf-8")
        self.assertIn("## Befunde", review)
        self.assertIn("**Spec** Pending assessment.", review)
        self.assertIn("Historical reconstruction", review)
        self.assertIn("passender Arbeitsstand", review)
        self.assertIn("Ticketnachweise nach Phase", (self.out / "timeline.md").read_text(encoding="utf-8"))
        self.assertEqual(self.journal()["events"][-1]["assessments"]["2"]["freshness"], "matching snapshot")
