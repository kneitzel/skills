"""Run one test layer. A skipped case is an outstanding platform check."""
from pathlib import Path
import platform
import sys
import unittest


def cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from cases(item)
        else:
            yield item


def needs_java(test):
    return test.id().startswith("test_java.") or test.id().endswith(
        (".test_junit_method_tags", ".test_journal_and_live_java", ".test_planned_java_file"))


if __name__ == "__main__":
    if sys.argv[1:] not in (["core"], ["java"]):
        sys.exit("Choose core or java")
    print(platform.platform(), sys.version, flush=True)
    suite = unittest.defaultTestLoader.discover(str(Path(__file__).resolve().parent))
    selected = unittest.TestSuite(t for t in cases(suite) if needs_java(t) == (sys.argv[1] == "java"))
    result = unittest.TextTestRunner(verbosity=2).run(selected)
    sys.exit(0 if result.testsRun and result.wasSuccessful() and not result.skipped else 1)
