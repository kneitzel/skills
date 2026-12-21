"""Language, stale inputs and diagnostic checks through the installed command."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

PLUGIN = Path(__file__).resolve().parents[2] / "plugins/documentation"


class Editions(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.repo = self.root / "example"
        docs = self.repo / "docs"
        docs.mkdir(parents=True)
        (docs / "README.md").write_text("""# CSV

## Player guide

1. **Start** · [Export](export.md#export)
""")
        (docs / "export.md").write_text("""# CSV

## Functional specification

| ID | Action | Result |
| --- | --- | --- |
| EXP-01 | Export | Kopfzeile |

## Export
<!-- doc: id=export.save kind=task audience=user,player -->

Datei speichern.

## Verification by rule

| Rule | Code | Check |
| --- | --- | --- |
| EXP-01 | Export | Header |
""")
        (docs / "player.toml").write_text('audience="player"\ncontents="docs/README.md#player-guide"\n'
                                        'appendix=[]\nlink_only=[]\n')
        (docs / "roles.toml").write_text('[user]\nsections=["export.save"]\ntitle="Save"\nlang="en"\n')
        project = self.root / "project.toml"
        project.write_text('[documentation]\nlanguage="de"\nhandbooks="docs/roles.toml"\n'
                           'player_edition="docs/player.toml"\n[build]\n'
                           'editions=["internal","coverage","player","user"]\n')
        self.settings = self.root / "settings.json"
        self.settings.write_text(self.cli("settings", "--repo", ".", "--project", project))
        review = self.root / "review.json"
        review.write_text(json.dumps({"decisions": {"encoding": {"status": "open"}}}))
        checks = self.root / "checks"
        self.cli("verify-documentation", "--settings", self.settings, "--out", checks,
                 "--outcomes", review, expected=2)
        self.books = self.root / "books"
        self.command = ("build-documentation", "--settings", self.settings, "--verification",
                        checks / "verification.json", "--out", self.books)

    def cli(self, *args, expected=0, env=None):
        result = subprocess.run([sys.executable, "-I", PLUGIN / "scripts/suite.py", *args],
                                cwd=self.repo, capture_output=True, text=True, env=env)
        self.assertEqual(expected, result.returncode, result.stderr)
        return result.stderr if expected else result.stdout

    def test_preview_uses_project_language_and_preserves_sources(self):
        self.cli(*self.command)
        for edition, label in (("coverage", "Funktionale Abdeckung"), ("internal", "Interne Vorschau"),
                               ("player", "Spielerhandbuch")):
            html = (self.books / f"{edition}.html").read_text(encoding="utf-8")
            self.assertIn('lang="de"', html)
            self.assertIn(label, html)
            self.assertEqual("Offene Produktentscheidung encoding" in html, edition != "player")
        user = (self.books / "user.html").read_text(encoding="utf-8")
        self.assertIn('lang="en"', user)
        self.assertIn("Source language of chapters: German", user)
        self.assertIn("Datei speichern.", user)
        self.assertNotIn("encoding", user)
        snapshot = json.loads(self.settings.read_text())
        snapshot["documentation"]["language"] = "en"
        self.settings.write_text(json.dumps(snapshot))
        self.assertIn("Refresh verification", self.cli(*self.command, expected=1))

    def test_missing_pandoc(self):
        self.assertIn("pandoc", self.cli(*self.command, expected=1, env={**os.environ, "PATH": ""}))
        self.assertFalse(self.books.exists())
