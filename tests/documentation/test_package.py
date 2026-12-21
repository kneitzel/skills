"""Audit the distributable tree, including files outside version control."""
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugins" / "documentation"
PRIVATE = re.compile(r"(?i)(?:/Users/[^/\s]+/|/home/[^/\s]+/|[A-Z]:[\\/]Users[\\/]|"
                     r"ssh://|git@|https?://[^/\s]*\.(?:internal|local)(?:/|\s)|"
                     r"-----BEGIN [A-Z ]*PRIVATE KEY-----)")


def audit(folder):
    for path in folder.rglob("*"):
        if path.is_symlink() or not path.resolve().is_relative_to(folder.resolve()):
            raise ValueError(f"Linked resource: {path}")
        if path.is_file():
            if path.name != "LICENSE" and path.suffix not in {
                ".md", ".py", ".java", ".toml", ".json", ".yaml", ".txt"
            }:
                raise ValueError(f"Unexpected resource: {path}")
            if PRIVATE.search(path.read_text(encoding="utf-8")):
                raise ValueError(f"Private reference: {path}")


class Distribution(unittest.TestCase):
    def test_scope(self):
        audit(PLUGIN)
        self.assertEqual((PLUGIN / "LICENSE").read_bytes(), (ROOT / "LICENSE").read_bytes())

    def test_private_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "note.md").write_text("See https://git.example.internal/team")
            with self.assertRaisesRegex(ValueError, "Private reference"):
                audit(root)

    def test_external_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            try:
                (root / "note.md").symlink_to(ROOT / "LICENSE")
            except OSError as error:
                self.skipTest(str(error))
            with self.assertRaisesRegex(ValueError, "Linked resource"):
                audit(root)


def validate_catalog(root):
    import json
    def read(name):
        return json.loads((root / name).read_bytes())

    catalogs = [read(".agents/plugins/marketplace.json"), read(".claude-plugin/marketplace.json")]
    for catalog in catalogs:
        if catalog["name"] != "kneitzel" or [p["name"] for p in catalog["plugins"]] != ["documentation"]:
            raise ValueError("Invalid catalog")
        source = catalog["plugins"][0]["source"]
        if isinstance(source, dict):
            if source["source"] != "local":
                raise ValueError("Invalid source type")
            source = source["path"]
        if source != "./plugins/documentation":
            raise ValueError("Invalid plugin path")
    base = root / "plugins/documentation"
    audit(base)
    if (base / "LICENSE").read_bytes() != (root / "LICENSE").read_bytes():
        raise ValueError("License mismatch")
    manifest = read("plugins/documentation/plugin.json")
    other = read("plugins/documentation/.claude-plugin/plugin.json")
    for key in ("name", "version", "author", "repository", "license", "description"):
        if not manifest[key] or manifest[key] != other[key]:
            raise ValueError("Manifest mismatch for " + key)
    if manifest["name"] != "documentation" or not re.fullmatch(r"\d+\.\d+\.\d+", manifest["version"]):
        raise ValueError("Plugin identity")
    expected = {"baseline-product-docs", "document-ticket", "maintain-product-docs",
                "verify-documentation", "document-changes", "build-documentation"}
    if {s.name for s in (base / "skills").iterdir()} != expected:
        raise ValueError("Unexpected skill set")
    for name in expected:
        skill = base / "skills" / name
        contents = (skill / "SKILL.md").read_text(encoding="utf-8")
        if not contents.startswith(f"---\nname: {name}\ndescription: ") or "../../scripts/suite.py" not in contents:
            raise ValueError("Incorrect skill name or entry point " + name)
        if "$" + name not in (skill / "agents/openai.yaml").read_text(encoding="utf-8"):
            raise ValueError("Agent prompt " + name)
    for file in [base / "README.md", *base.glob("skills/*/SKILL.md"), *base.glob("references/*.md")]:
        for link in re.findall(r"\]\(([^)#]+)", file.read_text(encoding="utf-8")):
            if link.startswith("https://"):
                continue
            target = (file.parent / link).resolve()
            if not target.is_file() or not target.is_relative_to(base):
                raise ValueError(f"Missing package reference in {file}: {link}")


class Catalog(unittest.TestCase):
    def test_published_scope(self):
        validate_catalog(ROOT)

    def test_defects(self):
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for name in (".agents", ".claude-plugin", "plugins"):
                shutil.copytree(ROOT / name, root / name)
            shutil.copyfile(ROOT / "LICENSE", root / "LICENSE")
            for name, old, new in [
                (".agents/plugins/marketplace.json", "./plugins/documentation", "./missing"),
                ("plugins/documentation/plugin.json", '"version": "', '"version": "7'),
                ("plugins/documentation/skills/document-changes/SKILL.md", "name: document-changes", "name: document-ticket"),
                ("plugins/documentation/README.md", "commands.md", "missing.md"),
                ("plugins/documentation/LICENSE", "MIT", "XX")
            ]:
                path = root / name
                original = path.read_bytes()
                with self.subTest(path=name):
                    path.write_bytes(original.replace(old.encode(), new.encode()))
                    with self.assertRaises(ValueError):
                        validate_catalog(root)
                    path.write_bytes(original)
