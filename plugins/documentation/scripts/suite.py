"""Portable entry point for the six documentation skills. Python 3.11+."""
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
STAGES = {"baseline-product-docs": "baseline", "maintain-product-docs": "impact", "verify-documentation": "verify",
          "document-changes": "integration", "build-documentation": "build"}
sys.path.insert(0, str(HERE))


def main(args):
    if not args or args[0] in ("-h", "--help"):
        print("Usage: python suite.py COMMAND --help\nCommands: settings, document-ticket, " +
              ", ".join(STAGES))
        return 0
    command, *args = args
    if command in ("settings", "document-ticket"):
        script = HERE / ("settings.py" if command == "settings" else "ticket.py")
    elif command in STAGES:
        script = HERE / (STAGES[command] + ".py")
    else:
        raise ValueError(f"Unknown command {command}")
    return runpy.run_path(str(script))["main"](args)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        sys.exit(main(sys.argv[1:]))
    except FileNotFoundError as error:
        sys.exit(f"Missing file or tool {error.filename!r}. Check the supplied path and required tools.")
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Review required. {error}")
