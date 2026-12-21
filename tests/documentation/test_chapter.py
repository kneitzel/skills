import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

PACKAGE = Path(__file__).resolve().parents[2] / "plugins/documentation"


class Chapter(unittest.TestCase):
    def test_first_chapter(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "example"
            docs = repo / "docs"
            docs.mkdir(parents=True)
            index = docs / "README.md"
            index.write_text("# Existing notes\n\n[Export](export.md)\n")
            chapter = (PACKAGE / "templates/chapter.md").read_bytes()
            (docs / "export.md").write_bytes(chapter)
            for name in ("export.py", "test_export.py"):
                (repo / name).write_text("# Example\n")

            def command(*args):
                return subprocess.check_output([sys.executable, "-I", PACKAGE / "scripts/suite.py", *args], cwd=root)

            (root / "prefs.toml").write_text('[documentation]\nlanguage="de"')
            (root / "resolved.json").write_bytes(command("settings", "--repo", repo, "--project", "prefs.toml"))
            for key, args in enumerate([[], ["--rule", "EXP-01"], ["--changed", "export.py"]]):
                out = root / str(key)
                command("maintain-product-docs", "--out", out, "--settings", "resolved.json", *args)
                self.assertEqual(json.loads((out / "scope.json").read_bytes())["sections"],
                                 {"EXP-01": ["export.save", "export.writer"]})
                self.assertIn("Dokumentation prüfen", (out / "impact.md").read_text(encoding="utf-8"))
            self.assertTrue(index.read_text().startswith("# Existing notes"))
            self.assertEqual((docs / "export.md").read_bytes(), chapter)
