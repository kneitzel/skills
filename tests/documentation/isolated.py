"""Run both examples using only an installed copy and separate user inputs."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def snapshot(plugin):
    return {f.relative_to(plugin): hashlib.sha256(f.read_bytes()).digest()
            for f in plugin.rglob("*") if f.is_file()}


def main():
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        plugin = shutil.copytree(ROOT / "plugins/documentation", work / "installed plugin")
        initial = snapshot(plugin)
        for obj in [*plugin.rglob("*"), plugin]:
            obj.chmod(0o555 if obj.is_dir() else 0o444)
        try:
            suite = [sys.executable, "-I", plugin / "scripts/suite.py"]
            help_text = subprocess.check_output([*suite, "--help"], cwd=work, text=True)
            for name in ["settings", *(s.name for s in (plugin / "skills").iterdir())]:
                if name not in help_text:
                    raise RuntimeError(f"Undocumented command {name}")
                subprocess.run([*suite, name, "--help"], cwd=work, stdout=subprocess.DEVNULL, check=True)
            subprocess.run([sys.executable, "-I", ROOT / "examples/documentation/demo.py",
                            "--plugin", plugin, "--out", work / "user data"], cwd=work, check=True)
            if snapshot(plugin) != initial:
                raise RuntimeError("The installed plugin changed")
        finally:
            plugin.chmod(0o755)
            for obj in plugin.rglob("*"):
                obj.chmod(0o755 if obj.is_dir() else 0o644)


if __name__ == "__main__":
    main()
