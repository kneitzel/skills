"""Black-box checks for the installed documentation skills. All edits use disposable fixtures."""
from html.parser import HTMLParser
import json
import sys
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
CLI = [sys.executable, "-I", ROOT / "plugins/documentation/scripts/suite.py"]


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.targets = [], []

    def handle_starttag(self, name, attrs):
        values = dict(attrs)
        if "id" in values:
            self.ids.append(values["id"])
        if values.get("href","").startswith("#"):
            self.targets.append(values["href"][1:])


class Suite(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.repo = self.root / "Demo With Spaces"
        self.docs = self.repo / "docs"
        self.docs.mkdir(parents=True)
        self.index = self.docs / "README.md"
        self.index.write_text("# Guide\n\n### Player guide\n\n1. **Play** · [Start](game.md#start)\n")
        self.chapter = self.docs / "game.md"
        self.chapter.write_text("""# Game

## Functional specification

| ID | Action | Result |
| --- | --- | --- |
| PLAY-01 | Press Start | The game begins |

## Start
<!-- doc: id=game.start kind=task audience=player -->
<!-- relates: PLAY-01 -->

Choose **Start**.

### Implementation

Developer secret.

## Verification by rule

| Rule | Code | Check |
| --- | --- | --- |
| PLAY-01 | [Implementation](../Play.java#L1) | [Test](../Test.java#L1) |
""")
        (self.docs / "player.toml").write_text('audience="player"\ncontents="docs/README.md#player-guide"\nappendix=[]\nlink_only=[]\n')
        self.project = self.root / "project.toml"
        self.project.write_text('[documentation]\nplayer_edition="docs/player.toml"\n[build]\neditions=["internal","player","coverage"]\n')
        self.settings = self.root / "settings.json"
        self.settings.write_text(self.cli("settings","--repo",self.repo,"--project",self.project))
        self.config = ["--settings", self.settings]
        self.ticket = self.root / "01.md"
        self.ticket.write_text("# Play\n")
        self.java = self.repo / "Play.java"
        self.java.write_text("class Play { public static void main(String[] args) {} }\n")
        (self.repo / "Test.java").write_text("// Synthetic example\n")
        (self.repo / ".gitignore").write_text("target/\n")
        self.git("init","-q")
        self.base = self.commit("baseline")
        self.journal = self.root / "journal"
        self.checks = self.root / "checks"
        self.books = self.root / "books"
        self.assessment = self.root / "outcomes.json"
        self.fact = dict(id="PLAY-01/S",status="Complete",summary="Start accepts a new game",
                         evidence=str(self.repo/"Test.java")+"#L1")
        self.assessment.write_text(json.dumps({"outcomes":[self.fact]}))

    def git(self, *args):
        return subprocess.check_output(["git","-c","user.name=Test","-c","user.email=test@example.invalid",
                                        "-c",f"core.hooksPath={os.devnull}","-c","commit.gpgSign=false",*args],
                                       cwd=self.repo,text=True).strip()

    def commit(self, msg):
        self.git("add",".")
        self.git("commit","-qm",msg)
        return self.git("rev-parse","HEAD")

    def cli(self, *args, code=0):
        proc = subprocess.run([*CLI,*args],text=True,capture_output=True)
        self.assertEqual(proc.returncode,code,proc.stdout + proc.stderr)
        return proc.stdout if not code else proc.stderr

    def phase(self, action, *options, code=0):
        return self.cli("document-ticket",action,self.journal,*options,code=code)

    def start(self):
        self.phase("start",*self.config,"--repo",self.repo,"--ticket",self.ticket,
                   "--rule","PLAY-01","--track","Play.java")

    def verify(self,*args,code=0):
        return self.cli("verify-documentation",*self.config,"--out",self.checks,
                        "--outcomes",self.assessment,*args,code=code)

    def build(self,code=0):
        return self.cli("build-documentation",*self.config,"--verification",self.checks/"verification.json",
                        "--out",self.books,code=code)

    def roles(self):
        self.chapter.write_text(self.chapter.read_text().replace("audience=player","audience=user,developer")
            .replace("Choose **Start**.", "Choose **Start**. [Exit](#exit) · [Settings](#preferences)")
            .replace("### Implementation", """## Exit
<!-- doc: id=game.exit kind=task audience=user,developer -->

Close the game.

## Preferences
<!-- doc: id=game.prefs kind=reference audience=user -->

Local preferences.

## Reset
<!-- doc: id=game.reset kind=procedure audience=operator -->
<!-- relates: PLAY-01 -->

Restore the backup.

### Implementation
<!-- doc: id=game.design kind=implementation audience=developer -->
<!-- relates: PLAY-01 -->"""))
        self.book_config = self.docs/"books.toml"
        self.book_config.write_text("""[user]
lang="de"
title="Anleitung"
sections=["game.exit","game.start"]
appendix=["game.prefs"]
[integration]
lang="en"
title="Embedding"
sections=["game.start","game.exit"]
link_only=["game.prefs"]
[operator]
lang="en"
title="Recovery"
sections=["game.reset"]
[developer]
lang="en"
title="Design"
sections=["game.design"]
[specification]
lang="de"
title="Anforderungen"
chapters=["docs/game.md"]
""")
        self.project.write_text('[documentation]\nhandbooks="docs/books.toml"\n[build]\n'
                                'editions=["user","integration","developer","operator","specification"]\n')
        self.settings.write_text(self.cli("settings","--repo", self.repo, "--project", self.project))

    def test_role_boundaries_order_and_rule_anchors(self):
        self.roles()
        self.verify()
        self.build()
        read = lambda name: (self.books/(name+".html")).read_text()
        user = read("user")
        self.assertIn('lang="de"',user)
        self.assertIn("Zurück",user)
        self.assertIn('href="#section-game.exit"',user)
        self.assertLess(user.index("Close the game"),user.index("Choose"))
        self.assertIn("Local preferences",user)
        self.assertNotIn("Local preferences",read("integration"))
        self.assertIn("game.md#preferences",read("integration"))
        self.assertIn('id="PLAY-01"',read("specification"))
        self.assertIn("Erwartetes Ergebnis",read("specification"))
        for name in ("user","integration","operator","developer","specification"):
            html = read(name)
            self.assertEqual("The game begins" in html,name=="specification")
            self.assertEqual("Developer secret" in html,name=="developer")
            self.assertEqual("Restore the backup" in html,name=="operator")
            self.assertNotIn("Test.java",html)
            self.assertNotIn("relates:",html)

    def test_invalid_handbook_choices(self):
        self.roles()
        before = self.book_config.read_text()
        for old,new,message in (
            ('"game.reset"', '"game.design"', "Wrong audience"),
            ('"game.design"', '"game.start"', "section kind"),
            ('"game.reset"', '"game.unknown"', "Unknown operator"),
            ('"game.reset"', '"game.reset","game.reset"', "duplicate"),
            ('appendix=["game.prefs"]', '', "Unclassified user link"),
            ('link_only=["game.prefs"]', 'link_only=["game.exit"]', "conflicting"),
            ('"docs/game.md"', '"docs/README.md"', "every specification chapter"),
            ('"game.reset"]', '"game.reset"]\nreferences=["../project.toml"]', "non-project"),
            ('"game.reset"]', '"game.reset"]\nreferences=["Play.java#L9"]', "Invalid line"),
            ('"game.reset"]', '"game.reset"]\ninclude_all=true', "unknown fields"),
        ):
            with self.subTest(message=message):
                self.book_config.write_text(before.replace(old,new))
                self.verify()
                self.assertIn(message,self.build(code=1))
                self.assertFalse(self.books.exists())

    def test_selection_extension_and_plain_tree_fingerprint(self):
        self.roles()
        (self.repo/".git").rename(self.root/"metadata")
        self.verify()
        self.cli("build-documentation",*self.config,"--verification",self.checks/"verification.json",
                 "--out",self.books,"--edition","developer","--edition","operator")
        self.assertEqual(len(list(self.books.glob("*.html"))),2)
        self.book_config.write_text(self.book_config.read_text()+"\n")
        self.assertIn("Refresh verification",self.build(code=1))
        self.verify()
        self.build()
        self.assertEqual(len(list(self.books.glob("*.html"))),5)
        (self.books/"user.html").write_text("Keep")
        self.assertIn("Preserve existing",self.build(code=1))
        self.assertEqual((self.books/"user.html").read_text(),"Keep")

    def test_multiple_line_references_give_one_reason(self):
        self.chapter.write_text(self.chapter.read_text().replace("[Test]", "[Also](../Play.java) [Test]"))
        impact = self.root/"impact"
        self.cli("maintain-product-docs",*self.config,"--out",impact,"--changed","Play.java")
        self.assertEqual(json.loads((impact/"scope.json").read_text())["rules"]["PLAY-01"],["file Play.java"])

    def test_journal_and_live_java(self):
        def compile_java():
            subprocess.run(["javac","-g","-d",self.repo/"target/classes",self.java],check=True)
        compile_java()
        self.start()
        self.java.write_text('class Play {\n public static void main(String[] args) { System.out.println("ok"); }\n}\n')
        compile_java()
        self.phase("update","--check","Launcher","--instrument","java","--loaded-class","Play","target/classes",
                   "--","java","-cp","target/classes","Play")
        notes = self.root/"notes.json"
        notes.write_text(json.dumps([dict(section=s,id=n,summary="Checked") for s,n in
                        [("findings","Standards"),("findings","Spec"),("behavior","Start"),
                         ("tests","Test"),("product_documentation","Guide"),("decisions","None")]]))
        self.phase("update","--notes",notes)
        self.phase("review")
        self.assertIn("line 1/2", (self.journal/"technical.md").read_text())
        self.assertIn("Play.<init>()V", (self.journal/"technical.md").read_text())
        self.verify("--journal",self.journal/"journal.json")
        self.java.write_text(self.java.read_text()+"\n")
        self.assertIn("Refresh verification", self.build(code=1))
        self.verify("--journal",self.journal/"journal.json",code=2)
        (self.journal/"review.md").write_text("human")
        self.assertIn("edited output",self.phase("review",code=2))

    def test_impact_links_and_audience(self):
        impact = self.root/"impact"
        self.cli("maintain-product-docs",*self.config,"--out",impact,"--changed","Play.java")
        self.assertIn("game.start",(impact/"impact.md").read_text())
        self.verify()
        self.build()
        self.build()
        for name in ("internal","player","coverage"):
            html = (self.books/(name+".html")).read_text()
            parser = Links()
            parser.feed(html)
            self.assertEqual(set(parser.targets)-set(parser.ids),set())
            self.assertEqual(len(parser.ids),len(set(parser.ids)))
            self.assertEqual("Developer secret" in html,name=="internal")
        self.chapter.write_text(self.chapter.read_text().replace("audience=player","audience=developer"))
        self.assertIn("Refresh verification",self.build(code=1))
        self.verify()
        self.assertIn("Wrong audience",self.build(code=1))

    def test_planned_java_file(self):
        self.phase("start",*self.config,"--repo",self.repo,"--ticket",self.ticket,
                   "--rule","PLAY-01","--track","New.java")
        java = self.repo / "New.java"
        java.write_text('class New { public static void main(String[] args) { System.out.println("new"); } }\n')
        subprocess.run(["javac","-g","-d",self.repo/"target/classes",java],check=True)
        self.phase("update","--check","New","--instrument","java","--","java","-cp","target/classes","New")
        self.phase("review")
        report = (self.journal/"technical.md").read_text()
        self.assertIn("added class",report)
        self.assertIn("class 1/1",report)
        (self.journal/"run-2.exec").write_bytes(b"replaced")
        self.phase("review")
        self.assertIn("Excluded",(self.journal/"technical.md").read_text())

    def test_changed_evidence(self):
        self.verify()
        self.assessment.write_text("{}")
        self.assertIn("Reverify changed inputs",self.build(code=1))

    def test_navigation_table_in_index(self):
        self.index.write_text(self.index.read_text()+"\n## Functional specification\n\n| Feature | Rule |\n| --- | --- |\n| Game | PLAY-01 |\n")
        self.verify()
        self.build()

    def test_reject_invalid_links_and_ids(self):
        text = self.chapter.read_text()
        for old,new in (("#L1","#L99"),("relates: PLAY-01","relates: PLAY-02"),("## Start","## Other")):
            self.chapter.write_text(text.replace(old,new))
            self.verify(code=1)

    def test_partial_mapping_and_code_literals(self):
        self.chapter.write_text(self.chapter.read_text().replace("| PLAY-01 |","| `PLAY-01` |")
                                .replace("The game begins","Exactly `5 m`"))
        impact = self.root/"impact"
        self.cli("maintain-product-docs",*self.config,"--out",impact,"--changed","Play.java",
                 "--changed","config.py",code=2)
        self.assertIn("Exactly 5 m",(impact/"impact.md").read_text())
        self.assertEqual(json.loads((impact/"scope.json").read_text())["unmapped"],["config.py"])

    def test_no_test_sources_in_player_guide(self):
        self.chapter.write_text(self.chapter.read_text().replace("Choose", "[Tests](../Test.java#L1) Choose"))
        self.verify()
        self.assertIn("Unclassified player link", self.build(code=1))

    def test_gaps_and_decisions(self):
        self.assessment.write_text(json.dumps({"outcomes":[self.fact,self.fact]}))
        self.assertIn("duplicate",self.verify(code=1))
        self.assessment.write_text(json.dumps({"outcomes":[dict(self.fact,status="Missing",critical=True)],
                                               "decisions":{"D1":{"status":"open"}}}))
        for mode in ("report","findings","propose"):
            settings = json.loads(self.settings.read_text())
            settings["review"]["test_gaps.mode"]["value"] = mode
            self.settings.write_text(json.dumps(settings))
            self.verify(code=2)
            result = json.loads((self.checks/"verification.json").read_text())
            self.assertEqual(len(result["blockers"]),2)
            self.assertEqual(bool(result["findings"]),mode!="report")
            self.assertEqual("proposal" in str(result["findings"]),mode=="propose")
        self.assessment.write_text("{}")
        self.verify(code=2)
        self.assertIn("Unassessed",(self.checks/"verification.md").read_text())

    def test_reversals_and_unassigned_paths(self):
        file = self.repo/"once"
        file.write_text("x")
        first = self.commit("temporary")
        file.unlink()
        (self.repo/"extra").write_text("unassigned")
        end = self.commit("replace")
        manifest = self.root/"changes.toml"
        manifest.write_text(f'''[[projects]]
repo = "{self.repo.as_posix()}"
base = "{self.base}"
result = "{end}"
[[projects.tickets]]
id = "01"
ticket = "{self.ticket.as_posix()}"
report = "{self.ticket.as_posix()}"
base = "{self.base}"
result = "{first}"
risks = []
''')
        folder = self.root/"integration"
        self.cli("document-changes","--manifest",manifest,"--out",folder)
        groups = json.loads((folder/"changes.json").read_text())[0]["groups"]
        self.assertEqual(groups["Touched without net change"], ["once"])
        self.assertEqual(groups["Net paths outside ticket comparisons"], ["extra"])
        (folder/"changes.md").write_text("Human edits")
        self.assertIn("Preserve",self.cli("document-changes","--manifest",manifest,"--out",folder,code=1))


if __name__ == "__main__":
    unittest.main()
