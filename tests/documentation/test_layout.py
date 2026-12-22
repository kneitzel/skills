"""Exercise the documented multi-module example through the public CLI."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class Layout(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name).resolve()
        self.repo = shutil.copytree(ROOT / "examples/modular", self.work / "project")
        self.docs = self.repo / "docs"
        self.settings = self.work / "settings.json"
        self.settings.write_text(self.cli("settings", "--repo", "."))

    def cli(self, *args, status=0):
        result = subprocess.run([sys.executable, "-I", ROOT / "plugins/documentation/scripts/suite.py", *args],
                                cwd=self.repo, text=True, capture_output=True)
        self.assertEqual(status, result.returncode, result.stderr)
        return result.stderr if status else result.stdout

    def verify(self, error=None):
        output = self.cli("verify-documentation", "--settings", self.settings, "--out", self.work / "checks",
                          status=1 if error else 0)
        if error:
            self.assertIn(error, output)

    def test_inventory_and_preview(self):
        self.cli("baseline-product-docs", "--settings", self.settings, "--mode", "A", "--out", self.work / "plan")
        self.assertIn("modules/parser/README.md", (self.work / "plan/inventory.md").read_text(encoding="utf-8"))
        self.assertIn('id = "export"', (self.work / "plan/suggested.toml").read_text(encoding="utf-8"))
        self.cli("maintain-product-docs", "--settings", self.settings, "--changed", "parser/README.md",
                 "--out", self.work / "impact", status=2)
        scope = json.loads((self.work / "impact/scope.json").read_bytes())
        self.assertEqual(["docs/modules/parser/README.md"], scope["chapters"])
        self.verify()
        self.cli("build-documentation", "--settings", self.settings, "--out", self.work / "books",
                 "--verification", self.work / "checks/verification.json")
        html = (self.work / "books/internal.html").read_text(encoding="utf-8")
        for group in ("modules/parser", "modules/writer", "topics/export"):
            self.assertIn(f"{group}<ol>", html)
        user = (self.work / "books/user.html").read_text(encoding="utf-8")
        self.assertIn("Choose Export", user)
        self.assertNotIn("Internal buffer", user)

    def test_wrong_entry(self):
        (self.repo / "parser/README.md").write_text("[wrong](../docs/modules/writer/README.md)")
        self.verify("Link ")

    def test_orphan_cycle(self):
        for name, target in (("x", "y"), ("y", "x")):
            (self.docs / f"{name}.md").write_text(f"[next]({target}.md)")
        self.verify("Unreachable")

    def test_missing_module(self):
        pom = self.repo / "pom.xml"
        pom.write_text(pom.read_text().replace("</modules>", "<module>extra</module></modules>"))
        self.verify("extra")

    def test_missing_topic(self):
        (self.docs / "topics/export/README.md").rename(self.docs / "topics/export/start.md")
        guide = self.docs / "handbooks/user.md"
        guide.write_text(guide.read_text().replace("README.md", "start.md"))
        (self.docs / "README.md").write_text("[export](topics/export/start.md)")
        (self.docs / "modules/writer/README.md").write_text("# Writer")
        self.verify("Missing chapter")

    def test_bad_source_link(self):
        intro = self.repo / "writer/README.md"
        intro.write_text(intro.read_text() + "\n[broken](../missing.md)\n")
        self.verify("missing.md")

    def test_explicit_modules(self):
        data = json.loads(self.settings.read_bytes())
        data["documentation"]["modules"] = ["parser", "writer"]
        self.settings.write_text(json.dumps(data))
        (self.repo / "pom.xml").unlink()
        self.verify()

    def test_duplicate_rule(self):
        spec = self.docs / "SPECIFICATION.md"
        spec.write_text(spec.read_text() + spec.read_text().splitlines()[-1] + "\n")
        self.verify("duplicate rule EXP-01")

    def test_unselected_task(self):
        (self.docs / "modules/parser/README.md").write_text(
            "# Parser\n\n## Import\n<!-- doc: id=parser.read kind=task audience=user -->\nRead the header.\n")
        self.verify("Unassigned user sections")

    def test_changed_intro_requires_review(self):
        self.verify()
        path = self.repo / "parser/README.md"
        path.write_text(path.read_text() + "\nRead a header.\n")
        message = self.cli("build-documentation", "--settings", self.settings, "--out", self.work / "books",
                           "--verification", self.work / "checks/verification.json", status=1)
        self.assertIn("Refresh verification", message)

    def test_inventory_uses_owner_for_split_guide(self):
        folder = self.docs / "topics/export"
        page = folder / "README.md"
        text = page.read_text()
        start, end = text.index("## Export"), text.index("## Functional specification")
        page.write_text(text[:start] + "[Save](guide.md)\n\n" + text[end:])
        (folder / "guide.md").write_text(text[start:end].replace("export.save", "legacy.save"))
        self.cli("baseline-product-docs", "--settings", self.settings, "--mode", "A", "--out", self.work / "plan")
        plan = (self.work / "plan/suggested.toml").read_text(encoding="utf-8")
        self.assertIn('user = "docs/topics/export/guide.md"', plan)
        self.assertNotIn('id = "legacy"', plan)

    def test_wrong_owner(self):
        f = self.docs / "VERIFICATION.md"
        f.write_text(f.read_text().replace("### Export", "### Import"))
        chapter = self.docs / "topics/export/README.md"
        chapter.write_text(chapter.read_text().replace("VERIFICATION.md#export", "VERIFICATION.md#import"))
        self.verify("Check outcome")

    def test_missing_evidence(self):
        f = self.docs / "VERIFICATION.md"
        f.write_text(f.read_text().replace("| Missing |", "| Complete |"))
        self.verify("Missing evidence")

    def test_reject_workspace_fallback(self):
        f = self.docs / "VERIFICATION.md"
        (self.work / "review.md").write_text("# Historical review")
        f.write_text(f.read_text().replace("| — |", "| [Test](../../review.md) |"))
        self.verify("non-project file")

    def test_title_and_late_paragraph_cannot_replace_description(self):
        f = self.docs / "SPECIFICATION.md"
        before, body = f.read_text().split("### Export")
        text, table = body.split("| ID |")
        f.write_text(before + "### Export\n\n**Save CSV**\n\n| ID |" + table + text)
        self.verify("functional description before the rules for export")

    def test_each_capability_needs_its_own_description(self):
        f = self.docs / "SPECIFICATION.md"
        table = f.read_text().split("| ID |")[1].replace("EXP-01", "IMP-01")
        f.write_text(f.read_text() + "\n### Import\n\n| ID |" + table)
        self.verify("functional description before the rules for import")

    def test_preview_keeps_functional_context(self):
        self.verify()
        self.cli("build-documentation", "--settings", self.settings, "--out", self.work / "books",
                 "--verification", self.work / "checks/verification.json")
        html = (self.work / "books/specification.html").read_text(encoding="utf-8")
        self.assertLess(html.index("An analyst sends"), html.index('id="EXP-01"'))

    def test_missing_decision_context(self):
        f = self.docs / "SPECIFICATION.md"
        f.write_text(f.read_text().replace("Architecture decisions", "Other notes"))
        self.verify("architecture decisions")

    def test_specification_impact(self):
        self.cli("maintain-product-docs", "--settings", self.settings, "--changed", "docs/SPECIFICATION.md",
                 "--rule", "EXP-01", "--out", self.work / "impact")
        text = (self.work / "impact/impact.md").read_text(encoding="utf-8")
        self.assertIn("SPECIFICATION.md#export", text)

    def test_wrong_role(self):
        f = self.docs / "topics/export/README.md"
        f.write_text(f.read_text().replace("audience=user", "audience=developer"))
        self.verify("Wrong audience")

    def test_open_question(self):
        f = self.docs / "SPECIFICATION.md"
        f.write_text(f.read_text() + "\n## Open decisions\n\n| ID | Question |\n|---|---|\n| A1 | Include date? |\n")
        self.cli("verify-documentation", "--settings", self.settings, "--out", self.work / "checks", status=2)
        report = json.loads((self.work / "checks/verification.json").read_bytes())
        self.assertEqual(["Open product decision A1"], report["blockers"])

    def trace(self, expected, **settings):
        data = json.loads(self.settings.read_bytes())
        data["documentation"].update(settings)
        self.settings.write_text(json.dumps(data))
        self.cli("verify-documentation", "--settings", self.settings, "--out", self.work / "checks",
                 status=expected)
        return json.loads((self.work / "checks/verification.json").read_bytes())

    def evidence(self, path):
        page = self.docs / "VERIFICATION.md"
        page.write_text(page.read_text().replace("| Missing |", "| Complete |").replace(
            "| — | Check", f"| [Evidence]({path}) | Check"))

    def test_junit_method_tags(self):
        src = self.repo / "Test.java"
        src.write_text('class ExportTest {\n // @Tag("OLD-01")\n @Test @Tag("slow")\n'
                       ' @org.junit.jupiter.api.Tag("EXP-01") void header() {}\n'
                       ' @Test void technical() {}\n}\n')
        self.evidence("../Test.java#L4")
        report = self.trace(0, junit_sources=["*.java"])
        item = report["test_links"]["EXP-01"]
        self.assertEqual("automated", item["status"])
        self.assertEqual(["ExportTest.header"], [x["method"] for x in item["checks"]])
        self.cli("maintain-product-docs", "--settings", self.settings, "--changed", "Test.java",
                 "--out", self.work / "tag-impact")
        scope = json.loads((self.work / "tag-impact/scope.json").read_bytes())
        self.assertEqual(["test Test.java:3 ExportTest.header"], scope["rules"]["EXP-01"])
        src.write_text(src.read_text().replace("void technical", '@Tag("OLD-02") void technical'))
        report = self.trace(2)
        self.assertIn("Unknown requirement ID OLD-02", str(report["blockers"]))
        src.write_text(src.read_text().replace("EXP-01", "slow").replace("OLD-02", "EXP-01"))
        self.assertIn("Check evidence for EXP-01/header", str(self.trace(2)["blockers"]))

    def test_markers_and_unmapped_rules(self):
        check = self.repo / "check.py"
        check.write_text("# verifies: EXP-01/header\n")
        self.evidence("../check.py#L1")
        self.assertEqual("automated", self.trace(0, check_sources=["check.py"])["test_links"]["EXP-01"]["status"])
        check.write_text("# verifies: EXP-01/other\n")
        report = self.trace(2)
        self.assertEqual("unmapped", report["test_links"]["EXP-01"]["status"])
        self.assertIn("Unknown requirement ID EXP-01/other", str(report["blockers"]))
        self.assertIn("No linked check for EXP-01", report["blockers"])

    def test_manual_only_check(self):
        path = self.docs / "topics/export/README.md"
        path.write_text(path.read_text().replace("Choose Export", "<!-- manual: EXP-01/header -->\nChoose Export"))
        self.evidence("topics/export/README.md#export")
        report = self.trace(0, check_sources=["docs/topics/export/README.md"])
        self.assertEqual("manual-only", report["test_links"]["EXP-01"]["status"])

    def test_reject_outside_pattern(self):
        config = self.docs / "handbooks/documentation.toml"
        config.write_text(config.read_text().replace("[documentation]", '[documentation]\ncheck_sources = ["../*.py"]'))
        self.assertIn("project-relative", self.cli("settings", "--repo", ".", status=2))

    def continuous(self):
        (self.repo / "README.md").write_text("# Application\n\n[Docs](docs/README.md)\n")
        for tree in ("modules", "topics"):
            shutil.rmtree(self.docs / tree)
        self.settings.write_text(self.cli("settings", "--repo", "."))
        data = json.loads(self.settings.read_bytes())
        for field in ("modules", "topics"):
            del data["documentation"][field]
        data["documentation"]["continuous"] = True
        self.settings.write_text(json.dumps(data))
        handbooks = self.docs / "handbooks"
        (handbooks / "user.md").unlink()
        f = handbooks / "editions.toml"
        f.write_text(f.read_text().replace("handbooks/user.md", "USER_GUIDE.md"))
        (self.docs / "README.md").write_text(
            "# Tables\n\n[Guide](USER_GUIDE.md) · [Rules](SPECIFICATION.md) · [Evidence](VERIFICATION.md)\n")
        v = self.docs / "VERIFICATION.md"
        v.write_text(v.read_text() + "\n## Verification by rule\n\n### Export checks\n\n| ID | Code | Check |\n"
                     "| --- | --- | --- |\n| EXP-01 | Writer | Missing |\n")
        book = self.docs / "USER_GUIDE.md"
        book.write_text("# Tables\n\n## Contents\n\n1. [Prepare](#prepare)\n2. [Save](#save)\n\n"
                        "## Prepare\n<!-- doc: id=table.prepare kind=task audience=user -->\n"
                        "<!-- relates: EXP-01 -->\n\nChoose columns.\n\n"
                        "## Save\n<!-- doc: id=table.save kind=task audience=user -->\n"
                        "<!-- relates: EXP-01 -->\n\nChoose Export.\n")
        return book

    def test_continuous_manual(self):
        self.continuous()
        self.verify()
        self.cli("baseline-product-docs", "--settings", self.settings, "--mode", "A", "--out", self.work / "plan")
        result = json.loads((self.work / "plan/baseline.json").read_bytes())
        self.assertEqual(["export"], list(result["capabilities"]))
        self.cli("build-documentation", "--settings", self.settings, "--out", self.work / "books",
                 "--verification", self.work / "checks/verification.json")
        html = (self.work / "books/user.html").read_text()
        self.assertLess(html.index("Choose columns."), html.index("Choose Export."))

    def test_reordered_contents(self):
        book = self.continuous()
        book.write_text(book.read_text().replace("#prepare)", "#x)").replace("#save)", "#prepare)").replace("#x)", "#save)"))
        self.verify("chapter order")

    def test_index_only_is_not_a_manual(self):
        book = self.continuous()
        contents, text = book.read_text().split("## Prepare")
        book.write_text(contents.replace("](#", "](another.md#"))
        (self.docs / "another.md").write_text("# Extra\n\n## Prepare" + text)
        self.verify("primary user chapters")

    def register(self, kind="AUTOMATED_TEST", release="review"):
        settings = self.docs / "handbooks/documentation.toml"
        settings.write_text(settings.read_text().replace("[documentation]",
                            '[documentation]\ngap_register = "docs/VERIFICATION.md"'))
        self.settings.write_text(self.cli("settings", "--repo", "."))
        book = self.docs / "VERIFICATION.md"
        book.write_text(book.read_text() + "\n## Remaining checks\n\n"
                        "| Outcome | Kind | Functional | Environment | Evidence | Steps | Acceptance | Automation | Release |\n"
                        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
                        f"| EXP-01/header | {kind} | Missing | Linux | No check yet | Save | Header | assisted | {release} |\n")
        return book

    def test_gap_register_and_impact(self):
        self.register()
        self.verify()
        report = json.loads((self.work / "checks/verification.json").read_bytes())
        self.assertEqual({"AUTOMATED_TEST": 1}, report["check_counts"])
        self.assertEqual("Missing", report["outcomes"]["EXP-01/header"]["status"])
        self.cli("maintain-product-docs", "--settings", self.settings, "--rule", "EXP-01",
                 "--out", self.work / "impact")
        self.assertIn("EXP-01/header", (self.work / "impact/impact.md").read_text())

    def test_blocking_acceptance(self):
        self.register("DEVICE_TEST", "blocking")
        self.cli("verify-documentation", "--settings", self.settings, "--out", self.work / "checks", status=2)
        report = json.loads((self.work / "checks/verification.json").read_bytes())
        self.assertIn("EXP-01/header · Missing", report["blockers"])

    def test_unknown_gap_kind(self):
        self.register("unknown")
        self.verify("Invalid kind")

    def test_orphan_acceptance(self):
        book = self.register()
        book.write_text(book.read_text().replace("EXP-01/header | AUTOMATED", "EXP-01/obsolete | AUTOMATED"))
        self.verify("Reconcile remaining checks")

    def test_empty_gap_step(self):
        book = self.register()
        book.write_text(book.read_text().replace(" | Save | Header |", " | | Header |"))
        self.verify("nine verification fields")

    def test_missing_is_not_functionally_verified(self):
        book = self.register()
        book.write_text(book.read_text().replace("Missing | Linux", "Complete | Linux"))
        self.verify("Functional evidence")

    def test_swapped_gap_fields(self):
        book = self.register()
        book.write_text(book.read_text().replace("Environment | Evidence", "Evidence | Environment"))
        self.verify("Check column order")

    def test_duplicate_gap(self):
        book = self.register()
        book.write_text(book.read_text() + book.read_text().splitlines()[-1] + "\n")
        self.verify("Duplicate or empty check")
