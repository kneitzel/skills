"""Black-box baseline tests with disposable projects and no network access."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import shutil
import tempfile
import tomllib
import unittest

PLUGIN = Path(__file__).resolve().parents[2] / "plugins/documentation"
CLI = PLUGIN / "scripts/suite.py"


class Baseline(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.project = self.root / "Demo With Spaces"
        self.project.mkdir()
        self.source = self.project / "Start.java"
        self.source.write_text('class Start { public static void main(String[] args) {} }\n')
        (self.project / "guide.md").write_text("# Game\n\n## Start\n\nChoose Play.\n")
        self.settings = self.root / "settings.json"
        self.settings.write_text(self.cli("settings","--repo",self.project))
        self.out = self.root / "generated"
        self.plan = self.root / "plan.toml"
        self.plan.write_text('''[[capabilities]]
id="later"
title="Later"
priority=9
[[capabilities]]
id="play"
title="Play"
priority=1
sources=["Start.java#L1"]
user="guide.md#start"
''')

    def cli(self,*args,code=0):
        proc = subprocess.run([sys.executable, "-I", CLI, *args], cwd=self.root, encoding="utf-8", capture_output=True)
        self.assertEqual(proc.returncode, code, proc.stdout+proc.stderr)
        self.assertNotIn("Traceback",proc.stderr)
        return proc.stdout if not code else proc.stderr

    def scan(self,*args,plan=True,code=0):
        result = self.cli("baseline-product-docs","--settings",self.settings,"--out",self.out,
                          *(["--plan",self.plan] if plan else []),*args,code=code)
        return result if code else json.loads((self.out/"baseline.json").read_text())

    def review(self, key="play", guided=False, extra=None):
        data = tomllib.loads((self.out/"review-template.toml").read_text())
        row = next(item for item in data["reviews"] if item["id"]==key)
        row.update(summary="Reviewed the guide. Expected behavior is still open.",questions=["Which side starts?"])
        if key == "play":
            row["user"] = "current"
        if guided:
            row.update(owner="Fixture",date="2026-12-19",decision="Retain the question")
        row.update(extra or {})
        path = self.root / "record.toml"
        path.write_text("[[reviews]]\n" + "\n".join(f"{k} = {json.dumps(v)}" for k,v in row.items()))
        return path

    def test_from_code_without_chapters(self):
        state = self.scan(plan=False)
        self.assertEqual(state["active"],["start"])
        self.assertIn("Start.java",state["leads"])
        self.assertFalse((self.project/"docs").exists())
        self.assertTrue(any("index is missing" in m for m in state["warnings"]))

    def test_empty_repository(self):
        self.source.unlink()
        self.assertEqual(self.scan(plan=False)["active"],["discovery"])

    def test_independent_configuration(self):
        flags = []
        for option, value in (("workspace","B"),("project","A"),("run","C")):
            config = self.root / (option+".toml")
            config.write_text(f'[baseline]\nmode="{value}"\n[presentation]\ndefault="A"\n')
            flags.extend(["--"+option, config])
            self.settings.write_text(self.cli("settings","--repo",self.project,*flags))
            state = self.scan()
            self.assertEqual(state["mode"],value)
            self.assertEqual(state["mode_source"],option+".baseline.mode")
        self.assertEqual(self.scan("--mode","B")["active"],["play"])
        self.assertEqual(self.scan()["active"],["play","later"])
        config.write_text('[baseline]\nmode="D"\n')
        self.assertIn("baseline.mode",self.cli("settings","--repo",self.project,*flags,code=1))

    def test_inventory_cannot_submit(self):
        self.assertEqual(self.scan("--mode","A")["active"],[])
        self.scan("--mode","A","--record",self.review(),code=1)
        self.assertFalse(self.scan()["history"])

    def test_guided_handoff(self):
        self.scan("--mode","B")
        self.scan("--mode","B","--record",self.review("later",True),code=1)
        self.scan("--mode","B","--record",self.review(),code=1)
        self.assertEqual(self.scan("--mode","B","--record",self.review(guided=True))["active"],["later"])
        self.assertIn("Fixture",(self.out/"work.md").read_text())

    def test_resume_and_changed_source(self):
        state = self.scan("--limit","1")
        self.assertEqual(state["mode"],"C")
        self.assertEqual(state["active"],["play"])
        record = self.review()
        self.scan("--record",record)
        again = self.scan("--record",record)
        self.assertEqual(len(again["history"]["play"]),1)
        self.assertEqual(again["active"],["later"])
        self.assertEqual(len(again["questions"]),1)
        self.scan(plan=False,code=1)
        self.source.write_text("class Start {}\n")
        self.assertIn("Stale",self.scan("--record",record,code=1))
        state = self.scan()
        self.assertEqual(state["active"],["play","later"])
        self.assertEqual(state["capabilities"]["play"]["states"]["user"],"stale")
        self.assertEqual(state["questions"],[["play","Which side starts?"]])
        self.scan("--record",self.review(extra={"questions":[]}),code=1)
        decided = self.scan("--record",self.review(guided=True,extra={"questions":[]}))
        self.assertEqual(decided["questions"],[])
        self.assertEqual(len(decided["history"]["play"]),2)

    def test_missing_and_external_references(self):
        original = self.plan.read_text()
        for value in ("guide.md#unknown","../plan.toml","Start.java#L5","https://example.invalid/x"):
            self.plan.write_text(original.replace("guide.md#start",value))
            self.scan(code=1)

    def test_limit_restricts_submissions(self):
        self.scan("--limit","1")
        self.scan("--limit","1","--record",self.review("later"),code=1)
        next_batch = self.scan("--limit","1","--record",self.review())
        self.assertEqual(next_batch["active"],["later"])

    def test_plan_questions_cannot_disappear(self):
        plain = self.plan.read_text()
        self.plan.write_text(plain + 'questions=["Which side starts?"]\n')
        self.scan()
        self.scan("--record",self.review(extra={"questions":[]}),code=1)
        self.scan("--record",self.review())
        self.plan.write_text(plain)
        self.assertEqual(self.scan()["questions"],[["play","Which side starts?"]])
        self.scan("--record",self.review(extra={"questions":[]}),code=1)

    def test_duplicates_and_invalid_status(self):
        self.scan()
        self.scan("--record",self.review(extra={"spec":"current"}),code=1)
        self.plan.write_text(self.plan.read_text()*2)
        self.scan(code=1)

    def test_refuse_to_overwrite_edits(self):
        self.scan()
        path = self.out / "work.md"
        path.write_text("A human note")
        self.scan(code=1)
        self.assertEqual(path.read_text(),"A human note")

    def test_retired_capabilities_keep_history(self):
        self.scan()
        self.scan("--record",self.review())
        self.plan.write_text(self.plan.read_text().split("[[capabilities]]\nid=\"play\"")[0])
        state = self.scan()
        self.assertEqual(state["removed"],["play"])
        self.assertIn("play",state["history"])


    def test_empty_git_inventory_and_resume(self):
        for path in self.project.iterdir():
            path.unlink()
        subprocess.run(["git", "init", "-q", self.project], check=True)
        inventory = self.scan("--mode", "A", plan=False)
        self.assertEqual(inventory["revision"], "unborn")
        self.assertFalse(inventory["active"])
        self.assertEqual(inventory["capabilities"]["discovery"]["states"]["spec"], "missing")
        self.assertFalse((self.project / "docs").exists())
        self.source.write_text("class Start { public static void main(String[] args) {} }")
        self.assertIn("Start.java", self.scan(plan=False)["leads"])
        subprocess.run(["git", "-C", self.project, "add", "Start.java"], check=True)
        subprocess.run(["git", "-C", self.project, "-c", "user.name=Example", "-c",
                        "user.email=demo@example.invalid", "-c", "commit.gpgsign=false",
                        "commit", "-qm", "Synthetic entry point"], check=True)
        self.assertRegex(self.scan(plan=False)["revision"], r"^[0-9a-f]{40,64}$")

    def test_german_template_workflow(self):
        project_config = self.root / "project.toml"
        project_config.write_text('[documentation]\nlanguage = "de"\n')
        self.settings.write_text(self.cli("settings", "--repo", self.project, "--project", project_config))
        shutil.copyfile(PLUGIN / "templates/baseline-plan.toml", self.plan)
        self.scan("--mode", "A")
        state = self.scan("--mode", "B")
        self.assertEqual(state["active"], ["export"])
        self.assertIn("Bestandsaufnahme", (self.out / "inventory.md").read_text(encoding="utf-8"))
        self.assertIn("Offene Fragen", (self.out / "work.md").read_text(encoding="utf-8"))
        review = (PLUGIN / "templates/baseline-review.toml").read_text(encoding="utf-8")
        record = self.root / "review.toml"
        record.write_text(review.replace("CURRENT_BASIS", state["capabilities"]["export"]["basis"]))
        state = self.scan("--mode", "B", "--record", record)
        self.assertEqual(state["active"], [])
        self.assertEqual(state["history"]["export"][0]["decision"], "Keep encoding open.")
        self.scan("--mode", "B", "--record", record, code=1)

    def test_resume_previous_journal_format(self):
        self.scan()
        old = self.scan("--record", self.review())
        old.pop("checkout")
        journal = self.out / "baseline.json"
        journal.write_text(json.dumps(old), encoding="utf-8")
        manifest = self.out / ".documentation.json"
        previous = json.loads(manifest.read_text())
        previous["baseline.json"] = hashlib.sha256(journal.read_bytes()).hexdigest()
        manifest.write_text(json.dumps(previous))
        state = self.scan()
        self.assertEqual(state["history"], old["history"])
        self.assertEqual(state["checkout"], str(self.project))
        self.assertEqual(state["active"], ["later"])

    def test_identical_directory_names_do_not_mix(self):
        self.scan()
        other = self.root / "elsewhere" / self.project.name
        other.parent.mkdir()
        shutil.copytree(self.project, other)
        self.settings.write_text(self.cli("settings", "--repo", other))
        self.assertIn("checkout", self.scan(code=1))

    def test_invalid_limit_or_duplicate_reference(self):
        self.scan("--limit", "0", code=1)
        self.scan("--limit", "-1", code=1)
        self.scan("--mode", "A", "--limit", "2", code=1)
        self.plan.write_text(self.plan.read_text().replace('["Start.java#L1"]',
                                                           '["Start.java#L1","Start.java#L1"]'))
        self.assertIn("Invalid sources", self.scan(code=1))


if __name__ == "__main__":
    unittest.main()
