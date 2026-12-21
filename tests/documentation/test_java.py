"""Black-box Java checks. Use synthetic bytecode and only local test dependencies."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SUITE = Path(__file__).resolve().parents[2] / "plugins/documentation/scripts/suite.py"


class JavaMeasurements(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.repo = self.root / "example checkout"
        self.repo.mkdir()
        self.java = self.repo / "Example.java"
        self.java.write_text("class Example { public static void main(String[] args) {} }\n")
        (self.repo / ".gitignore").write_text("build/\n")
        self.git("init", "-q")
        self.git("add", ".")
        self.git("commit", "-qm", "Start")
        self.ticket = self.root / "ticket.md"
        self.ticket.write_text("# Empty export\n")
        self.out = self.root / "journal"
        self.project = self.root / "project.toml"
        self.project.write_text('[analysis]\ndiagrams=false\nmethod_coverage=false\n[presentation]\ndefault="A"\n')
        self.settings = self.root / "settings.json"
        self.classes = self.repo / "build/classes"

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=Example", "-c", "user.email=example@example.invalid",
                        "-c", f"core.hooksPath={os.devnull}", "-c", "commit.gpgSign=false", *args],
                       cwd=self.repo, check=True)

    def cli(self, *args, error=False):
        result = subprocess.run([sys.executable, "-I", SUITE, *args], cwd=self.repo,
                                text=True, capture_output=True)
        self.assertEqual(bool(result.returncode), error, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def phase(self, action, *args, **kwargs):
        return self.cli("document-ticket", action, self.out, *args, **kwargs)

    def start(self, *args):
        self.settings.write_text(self.cli("settings", "--repo", ".", "--project", self.project), encoding="utf-8")
        self.phase("start", "--settings", self.settings, "--repo", ".", "--ticket", self.ticket,
                   "--rule", "EXP-01", *args)

    def compile(self):
        subprocess.run(["javac", "-g", "-d", self.classes, self.java], check=True)

    def test_explicit_artifacts_and_stale_classes(self):
        cache = Path(os.environ.get("DOCUMENTATION_MAVEN_REPOSITORY", Path.home() / ".m2/repository"))
        jars = {"JACOCO_AGENT": "org/jacoco/org.jacoco.agent/0.8.16/org.jacoco.agent-0.8.16-runtime.jar",
                "JACOCO_CORE": "org/jacoco/org.jacoco.core/0.8.16/org.jacoco.core-0.8.16.jar"}
        for artifact in ("asm", "asm-tree", "asm-commons"):
            jars[artifact.upper().replace("-", "_")] = f"org/ow2/asm/{artifact}/9.11.1/{artifact}-9.11.1.jar"
        env = {"DOCUMENTATION_CLASSES": "build/classes", "DOCUMENTATION_MAVEN_REPOSITORY": str(self.root / "absent")}
        for name, path in jars.items():
            key = "DOCUMENTATION_" + name
            target = self.root / f"alternate {name}.jar"
            shutil.copyfile(os.environ.get(key, cache / path), target)
            env[key] = str(target)
        with patch.dict(os.environ, env):
            self.compile()
            self.start("--track", "Example.java")
            self.java.write_text('class Example {\n public static void main(String[] args) {\n'
                                 '   if (args.length == 0) System.out.println(new java.util.ArrayList<>());\n }\n}\n')
            self.compile()
            self.phase("update", "--check", "launcher", "--instrument", "java",
                       "--loaded-class", "Example", "build/classes", "--", "java", "-cp", self.classes, "Example")
            self.phase("review")
            def result():
                return json.loads((self.out / "technical.json").read_text())["Example.java"]
            data = result()
            self.assertTrue(data["classes"])
            self.assertTrue(data["methods"])
            self.assertIn(["added", "Example", "java.util.ArrayList"], data["edges"])
            self.assertNotIn("mermaid", (self.out / "technical.md").read_text(encoding="utf-8"))
            metrics = data["runs"]["2"]
            self.assertEqual(set(metrics), {"class", "line", "branch"})
            self.assertGreater(metrics["line"]["covered"], 0)
            self.assertEqual(1, metrics["branch"]["covered"])
            self.assertEqual(2, metrics["branch"]["total"])
            Path(env["DOCUMENTATION_ASM_TREE"]).unlink()
            self.phase("review")
            self.assertIn("Unavailable", result()["runs"]["2"])
            self.assertIn("DOCUMENTATION_ASM_TREE", (self.out / "technical.md").read_text(encoding="utf-8"))
            os.utime(self.classes / "Example.class", (1000, 1000))
            self.phase("review")
            self.assertIsNone(result()["edges"])
            self.assertIn("Excluded", result()["runs"]["2"])

    def test_missing_optional_tools(self):
        tools = self.root / "only git"
        tools.mkdir()
        git = Path(shutil.which("git")).resolve()
        try:
            (tools / git.name).symlink_to(git)
        except OSError:
            shutil.copy2(git, tools / git.name)
        with patch.dict(os.environ, {"PATH": str(tools), "DOCUMENTATION_MAVEN_REPOSITORY": str(self.root / "absent"),
                                     "DOCUMENTATION_JACOCO_AGENT": str(self.root / "absent.jar")}):
            self.assertIsNone(shutil.which("java"))
            self.assertIsNone(shutil.which("pandoc"))
            self.start()
            self.phase("update", "--check", "core", "--", sys.executable, "-V")
            self.phase("review")
            self.assertIn("passed", (self.out / "review.md").read_text(encoding="utf-8"))
            self.assertIn("DOCUMENTATION_JACOCO_AGENT", self.phase(
                "update", "--check", "unavailable", "--instrument", "java", "--", "java", "-version", error=True))
            self.out = self.root / "without declarations"
            self.start("--track", "Example.java")
            self.java.write_text("class Example {}\n")
            self.phase("review")
            self.assertIn("Source declarations unavailable", (self.out / "technical.md").read_text(encoding="utf-8"))
