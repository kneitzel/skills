"""Reconcile two independent repositories using the public manifest."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

PACKAGE = Path(__file__).resolve().parents[2] / "plugins/documentation"


class Integration(unittest.TestCase):
    def test_overlap_and_ancestry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "01.md").write_text("Export")
            manifest = (PACKAGE / "templates/two.toml").read_text()
            for i, label in enumerate(["api", "client"]):
                repo = root / label
                repo.mkdir()
                review = root / "reports" / label / "review.md"
                review.parent.mkdir(parents=True)
                review.write_text("Reviewed")

                def git(*args):
                    return subprocess.check_output(["git", "-c", "user.name=Demo", "-c",
                        "user.email=demo@example.invalid", "-c", "commit.gpgSign=false", *args],
                        cwd=repo, text=True).strip()

                def commit():
                    git("add", ".")
                    git("commit", "-qm", "example")
                    return git("rev-parse", "HEAD")

                git("init", "-q")
                feature = repo / "feature"
                feature.write_text("before")
                base = commit()
                feature.write_text("one")
                (repo / "temp").touch()
                mid = commit()
                feature.write_text("two")
                (repo / "temp").unlink()
                end = commit()
                (repo / "local").touch()
                self.assertEqual(git("diff", "--name-only", base, end), "feature")
                manifest = manifest.replace(str(1 + i * 2) * 40, base).replace(str(2 + i * 2) * 40, end)
                extra = f'[[projects.tickets]]\nid="02"\nticket="01.md"\nreport="01.md"\nbase="{mid}"\nresult="{end}"\nrisks=[]\n'
                manifest = manifest.replace(f'report = "reports/{label}/review.md"\nbase = "{base}"\nresult = "{end}"\nrisks = []',
                                            f'report = "reports/{label}/review.md"\nbase = "{base}"\nresult = "{end}"\nrisks = []\n'+extra)

            def check(text, expected=0):
                (root / "manifest.toml").write_text(text)
                result = subprocess.run([sys.executable, "-I", PACKAGE / "scripts/suite.py",
                    "document-changes", "--manifest", "manifest.toml", "--out", "summary"],
                    cwd=root, capture_output=True, text=True)
                self.assertEqual(result.returncode, expected, result.stderr)
                return result.stderr

            check(manifest)
            projects = json.loads((root / "summary/changes.json").read_bytes())
            self.assertEqual(len(projects), 2)
            for project in projects:
                self.assertEqual(project["groups"]["Net change"], ["feature"])
                self.assertEqual(project["groups"]["Overlapping comparisons"], ["feature"])
                self.assertEqual(project["groups"]["Touched without net change"], ["temp"])
                self.assertEqual((root / project["repo"] / "local").read_text(), "")
            self.assertIn("Duplicate", check(manifest.replace('repo = "client"', 'repo = "api"'), 1))
            self.assertIn("ancestor", check(manifest.replace(f'base = "{base}"\nresult = "{end}"',
                                                            f'base = "{end}"\nresult = "{base}"'), 1))
