"""Map rule IDs to declared tests. Keep structural traceability separate from evidence quality."""
from pathlib import Path
import re
import subprocess
import common as c


def sources():
    files = {}
    for kind in ("junit_sources", "check_sources"):
        for pattern in c.SETTINGS["documentation"].get(kind, []):
            paths = [p for p in c.ROOT.glob(pattern) if p.is_file()]
            c.require(paths, f"No test sources match {pattern}")
            for path in paths:
                c.require(path.resolve() == path and "\n" not in str(path) and "\r" not in str(path)
                          and (kind != "junit_sources" or path.suffix == ".java"),
                          f"Check test source {path}")
                c.require(path not in files, f"Overlapping test source patterns for {path}")
                files[path] = kind
    return files


def junit(paths):
    if not paths:
        return
    helper = Path(__file__).with_name("TestTags.java")
    run = subprocess.run(["java", "-Dfile.encoding=UTF-8", str(helper)], input="".join(f"{p}\n" for p in paths),
                         text=True, encoding="utf-8", stdout=subprocess.PIPE, check=True)
    for row in run.stdout.splitlines():
        idx, start, end, method, tags = row.split("\t")
        for rule in tags.split():
            yield rule, paths[int(idx)], int(start), int(end), "junit", method


MARKER = re.compile(r"(//|#|<!--)\s*(verifies|manual):\s*(.*)")


def markers(paths):
    for path in paths:
        for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            match = MARKER.fullmatch(line.strip())
            if not match:
                continue
            prefix, kind, value = match.groups()
            if prefix == "<!--":
                c.require(value.endswith("-->"), f"Unclosed marker at {path}:{i}")
                value = value[:-3]
            c.require(value.strip(), f"Empty marker at {path}:{i}")
            for key in value.split():
                yield key, path, i, i, "manual" if kind == "manual" else "automated", ""


def matches(entry, evidence, outcome):
    if "/" in entry["id"] and entry["id"] != outcome:
        return False
    file, _, anchor = evidence.partition("#")
    path = c.ROOT / entry["file"]
    if path != Path(file):
        return False
    if path.suffix == ".md" and anchor:
        _, blocks = c.section(path, anchor)
        comment = path.read_text(encoding="utf-8").splitlines()[entry["line"] - 1].strip()
        return any(n["t"] == "RawBlock" and n["c"][1].strip() == comment for n in blocks)
    span = re.fullmatch(r"L(\d+)(?:-L(\d+))?", anchor)
    return bool(span and entry["line"] <= int(span[1]) <= int(span[2] or span[1]) <= entry["end"])


def linked_checks(changed=None):
    """Read declared checks in all configured files or only the changed subset."""
    files = sources()
    paths = files.keys() if changed is None else files.keys() & changed
    yield from junit(sorted(p for p in paths if files[p] == "junit_sources"))
    yield from markers(sorted(p for p in paths if files[p] == "check_sources"))


def review(rules, results, blockers, lines, out, de):
    inventory = {rule: {"checks": []} for rule in sorted(rules)}
    for key, path, start, end, kind, method in linked_checks():
        rule = key.partition("/")[0]
        file = path.relative_to(c.ROOT).as_posix()
        if rule not in rules or (key != rule and key not in results):
            blockers.append(f"Unknown requirement ID {key} at {file}:{start}")
            continue
        inventory[rule]["checks"].append(dict(id=key, kind=kind, file=file, line=start, end=end, method=method))
    lines.append("## Prüfungen je Anforderung" if de else "## Checks by requirement")
    for rule, item in inventory.items():
        checks = item["checks"]
        status = "automated" if any(e["kind"] != "manual" for e in checks) else "manual-only" if checks else "unmapped"
        item["status"] = status
        if not checks:
            blockers.append(f"No linked check for {rule}")
        links = []
        for e in checks:
            url = c.local(c.ROOT / e["file"], out, f"L{e['line']}")
            label = e["method"] or f"{e['kind']} {e['id']} · {Path(e['file']).name}"
            links.append(f"[{label}]({url})")
        lines.append(" · ".join([f"**{rule}**", status, *links]))
    for key, outcome in results.items():
        if outcome["status"] in ("Complete", "Partial") and not any(
                matches(e, outcome["evidence"], key) for e in inventory[key.partition("/")[0]]["checks"]):
            blockers.append(f"Check evidence for {key} against its test ID and location")
    return inventory
