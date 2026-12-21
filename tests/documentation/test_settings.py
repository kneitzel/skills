"""Portable settings and file boundaries."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

PACKAGE = Path(__file__).resolve().parents[2] / "plugins/documentation"


class Settings(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.repo = self.root / "example project"
        self.repo.mkdir()
        self.package = shutil.copytree(PACKAGE, self.root / "read only")
        self.script = self.package / "scripts/suite.py"
        self.workspace = self.root / "docs/agents/documentation/workspace.toml"
        self.workspace.parent.mkdir(parents=True)
        self.workspace.write_text('[baseline]\nmode="B"\n')

    def cli(self, *args, cwd=None, error=False):
        result = subprocess.run([sys.executable, "-I", self.script, "settings", "--repo", ".", *args],
                                cwd=cwd or self.repo, capture_output=True, text=True)
        self.assertEqual(bool(result.returncode), error, result.stderr)
        return result.stderr if error else json.loads(result.stdout)

    def test_isolated(self):
        for file in self.package.rglob("*"):
            if file.is_file():
                file.chmod(0o444)
        self.addCleanup(lambda: [f.chmod(0o644) for f in self.package.rglob("*") if f.is_file()])
        standalone = self.cli()
        self.assertEqual(standalone["documentation"]["language"], "en")
        self.assertEqual(standalone["review"]["baseline.mode"]["value"], "C")
        self.assertEqual(self.cli("--repo", self.repo.name, cwd=self.root)["review"]["baseline.mode"]["value"], "B")
        self.assertEqual(self.cli(cwd=self.root)["repo"], str(self.root))
        self.assertFalse(list(self.package.rglob("*.pyc")))

    def test_resolution_and_invalid_switch(self):
        run = self.root / "run.toml"
        run.write_text('[analysis]\nmethods=false\n[presentation]\ndefault="A"\n')
        project = self.root / "project.toml"
        project.write_text('[documentation]\nlanguage="de"\n[presentation]\ndefault="B"\n')
        result = self.cli("--project", project, "--run", run, "--workspace", self.workspace)
        review = result["review"]
        self.assertEqual(result["documentation"]["language"], "de")
        self.assertEqual(review["presentation.default"]["value"], "A")
        self.assertEqual(review["baseline.mode"]["source"], "workspace.baseline.mode")
        self.assertFalse(review["analysis.methods"]["value"])
        self.assertTrue(review["analysis.classes"]["value"])
        self.assertTrue(review["analysis.diagrams"]["value"])
        self.assertEqual(review["presentation.sections.tests"]["value"], "A")
        for entry, message in [('methods=2', 'boolean'), ('absent=true', 'unknown')]:
            run.write_text('[analysis]\n' + entry)
            self.assertIn(message, self.cli("--run", run, error=True))
        self.assertIn("missing.toml", self.cli("--project", "missing.toml", error=True))
        self.assertIn("documentation", self.cli("--workspace", project, error=True))

    def test_invalid_project(self):
        project = self.root / "project.toml"
        for text in ['[documentation]\nindex="../outside.md"', '[documentation]\nlanguage="fr"',
                     '[build]\neditions=["user"]']:
            project.write_text(text)
            self.cli("--project", project, error=True)
        try:
            (self.repo / "linked").symlink_to(self.root, target_is_directory=True)
        except OSError as error:
            self.skipTest(str(error))
        project.write_text('[documentation]\nindex="linked/outside.md"')
        self.assertIn("relative", self.cli("--project", project, error=True))

    def test_output_guard(self):
        subprocess.run(["git", "init", "-q", self.repo], check=True)
        (self.repo / ".gitignore").write_text("/reports/\n")
        import runpy
        check = runpy.run_path(str(self.script.with_name("common.py")))["check_output"]
        check(self.repo, self.repo / "reports")
        check(self.repo, self.root / "reports")
        for path in (self.repo, self.repo / "src", self.package / "reports"):
            with self.assertRaises(ValueError):
                check(self.repo, path)
