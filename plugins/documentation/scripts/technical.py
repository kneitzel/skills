"""Opt-in live Java analysis for document-ticket."""
from collections import defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import quote
from journal_text import translator

HERE = Path(__file__).parent
METRICS = ("class", "method", "line", "branch")


def library(name):
    """Runtime dependencies come only from explicit local paths or the user's cache."""
    cache = Path(os.environ.get("DOCUMENTATION_MAVEN_REPOSITORY", Path.home() / ".m2/repository"))
    if name.startswith("jacoco-"):
        artifact = "org." + name.replace("-", ".")
        classifier = "-runtime" if name == "jacoco-agent" else ""
        default = cache / f"org/jacoco/{artifact}/0.8.16/{artifact}-0.8.16{classifier}.jar"
    else:
        default = cache / f"org/ow2/asm/{name}/9.11.1/{name}-9.11.1.jar"
    variable = "DOCUMENTATION_" + name.upper().replace("-", "_")
    path = Path(os.environ.get(variable, default)).expanduser().resolve()
    if not path.is_file():
        raise ValueError(f"Missing {name}. Set {variable} to the local jar.")
    return path


def flags(state):
    return {k.removeprefix("analysis.") for k, item in state["settings"]["review"].items()
            if k.startswith("analysis.") and item["value"]}


def run(*cmd):
    return subprocess.check_output(cmd, text=True, stderr=subprocess.PIPE).splitlines()


def binaries(root, entries):
    result = {}
    for entry in entries.values():
        if entry["kind"] == "class" and "$" not in entry["owner"]:
            path = root / (entry["owner"].replace(".", "/") + ".class")
            if not path.is_file():
                return {}
            for file in [path, *sorted(path.parent.glob(path.stem + "$*.class"))]:
                result[str(file)] = sha256(file.read_bytes()).hexdigest()
    return result


def inspect(repo, name, enabled):
    source = repo / name
    data = {"entries": {}, "edges": [], "binary": {}}
    if not source.exists():
        return data
    try:
        for line in run("java", HERE / "Declarations.java", source):
            kind, owner, key, a, b, digest = line.split("\t")
            if kind == "class" or "methods" in enabled:
                data["entries"][key] = dict(owner=owner, kind=kind, first=int(a), last=int(b), digest=digest)
    except (ValueError, OSError, subprocess.CalledProcessError):
        return {"error": "Source declarations unavailable"}
    if enabled - {"classes", "methods"}:
        classes = (repo / os.environ.get("DOCUMENTATION_CLASSES", "target/classes")).resolve()
        if not classes.is_relative_to(repo):
            raise ValueError("DOCUMENTATION_CLASSES must be inside the checkout")
        data["binary"] = binaries(classes, data["entries"])
        if not data["binary"] or any(Path(p).stat().st_mtime_ns < source.stat().st_mtime_ns for p in data["binary"]):
            data.update(binary={}, edges=None)
        elif enabled & {"dependencies", "diagrams"}:
            try:
                lines = run("jdeps", "--ignore-missing-deps", "-verbose:class", "-filter:none", *data["binary"])
                data["edges"] = sorted({(m[1], m[2]) for line in lines
                                        if (m := re.match(r"^\s+(\S+)\s+->\s+(\S+)", line)) and m[1] != m[2]})
            except (OSError, subprocess.CalledProcessError):
                data["edges"] = None
    return data


def baseline(state, repo):
    enabled = flags(state)
    return {name: inspect(repo, name, enabled) for name in state["tracked"] if enabled and name.endswith(".java")}


def collect(state, repo):
    return {name: inspect(repo, name, {"class_coverage"}).get("binary", {})
            for name in state.get("java", {})}


def measure(path, files, ranges, enabled):
    cp = [library(name) for name in ("jacoco-core", "asm", "asm-tree", "asm-commons")]
    counters = {key: defaultdict(int) for key in METRICS}
    for line in run("java", "-cp", os.pathsep.join(map(str, cp)), HERE / "Coverage.java", path, *files):
        owner, method, n, hits, covered, total = line.split("\t")
        n = int(n)
        if not any(a <= n <= b for a, b in ranges):
            continue
        for key, target in [("class", owner), ("method", owner + "." + method), ("line", n)]:
            counters[key][target] |= int(hits) > 0
        if int(total):
            hit, count = counters["branch"].get(n, (0, 0))
            counters["branch"][n] = hit + int(covered), count + int(total)
    results = {}
    for key, values in counters.items():
        if key + "_coverage" in enabled:
            if key == "branch":
                hits, total = map(sum, zip((0, 0), *values.values()))
            else:
                hits, total = sum(values.values()), len(values)
            results[key] = dict(covered=hits, total=total, details=dict(sorted(values.items())))
    return results


def diagram(edges):
    nodes = {name: f"t{i}" for i, name in enumerate(sorted({x for _, a, b in edges for x in (a, b)}))}
    lines = ["```mermaid", "flowchart LR"]
    for name, key in nodes.items():
        lines.append(f'  {key}["{name}"]')
    arrows = {"added": "==>|added|", "removed": "-. removed .->", "retained": "-->"}
    lines.extend(f"  {nodes[a]} {arrows[kind]} {nodes[b]}" for kind, a, b in edges)
    return "\n".join([*lines, "```"])


def report(state, repo, out):
    enabled = flags(state)
    last = state["events"][-1]
    result = {}
    tr = translator(state["settings"])
    text = ["# " + tr("Live Java analysis"),
            tr("Only tracked Java files changed since start. Links point into the local checkout.")]
    summaries = []
    for name, old in state.get("java", {}).items():
        if name not in last["delta"]:
            continue
        url = quote(Path(os.path.relpath(repo / name, out)).as_posix())
        text.append(f"## {name}")
        new = inspect(repo, name, enabled)
        info = result[name] = {}
        if "error" in old or "error" in new:
            info["error"] = "Source declarations unavailable"
            text.append(tr(info["error"]))
            continue
        for kind, option in [("class", "classes"), ("method", "methods")]:
            if option not in enabled:
                continue
            changes = info[option] = {}
            for key in sorted(old["entries"].keys() | new["entries"].keys()):
                a, b = old["entries"].get(key), new["entries"].get(key)
                if (b or a)["kind"] != kind or (a and b and a["digest"] == b["digest"]):
                    continue
                status = "removed" if not b else "added" if not a else "changed"
                changes[key] = dict(status=status, before=a, after=b)
                label = f"[`{key}`]({url}#L{b['first']}-L{b['last']})" if b else f"`{key}` (baseline L{a['first']}–{a['last']})"
                text.append(f"- {tr(status)} {tr(kind)} · {label}")
            summaries.append(f"{len(changes)} {tr(option)}")
        if enabled & {"dependencies", "diagrams"}:
            if old["edges"] is None or new["edges"] is None:
                text.append(tr("Dependency comparison unavailable. Compile both snapshots first."))
                info["edges"] = None
            else:
                before, after = (set(map(tuple, item["edges"])) for item in (old, new))
                edges = [(s, a, b) for s, group in [("added", after-before), ("removed", before-after),
                                                     ("retained", before & after)] for a, b in sorted(group)]
                changed = [edge for edge in edges if edge[0] != "retained"]
                info["edges"] = edges
                text.append(f'### {tr("Bytecode dependencies")} · {len(changed)} {tr("changed")} · {len(edges)} {tr("in union")}')
                if "dependencies" in enabled:
                    text.extend(f"- {tr(s)} · `{a}` → `{b}`" for s, a, b in changed)
                if "diagrams" in enabled and edges:
                    local = {a.rpartition(".")[0] for _, a, _ in edges}
                    small = changed or [e for e in edges if e[2].rpartition(".")[0] in local][:8] or edges[:8]
                    if small:
                        text.append(diagram(small))
                    text.extend(["<details><summary>" + tr("All referenced classes") + "</summary>", diagram(edges), "</details>"])
        if not any(k + "_coverage" in enabled for k in METRICS):
            continue
        runs = info["runs"] = {}
        text.append("### " + tr("Changed executable lines only") + "\n\n" +
                    tr("A hit requires a covered instruction on a changed line. "
                    "Branch counts use individual outcomes. A zero denominator means no measured opportunities."))
        for i, event in enumerate(state["events"], 1):
            check = event.get("check", {})
            if "jacoco" not in check:
                continue
            data = check["jacoco"]
            path = Path(data["path"])
            text.append(f"#### {i} · {check['label']}")
            assessment = last["assessments"][str(i)]
            if (assessment["freshness"] != "matching snapshot" or check["status"] != "passed"
                    or assessment["status"] != "passed" or not new["binary"]
                    or data["binary"].get(name) != new["binary"] or not path.is_file()
                    or sha256(path.read_bytes()).hexdigest() != data["digest"]):
                runs[i] = "Excluded · failed, stale, missing or unverified inputs"
                text.append(tr(runs[i]))
                continue
            try:
                metrics = measure(path, new["binary"], last["delta"][name]["ranges"], enabled)
            except (OSError, ValueError, subprocess.CalledProcessError) as error:
                runs[i] = "Unavailable · check execution data, bytecode, debug lines and local JaCoCo libraries"
                if isinstance(error, ValueError) and str(error).startswith("Missing "):
                    text.append(str(error))
                text.append(tr(runs[i]))
                continue
            runs[i] = metrics
            scores = " · ".join(f"{tr(key)} {m['covered']}/{m['total']}" for key, m in metrics.items())
            text.append(scores)
            summaries.append(f"{tr('run')} {i} · {scores}")
            text.append("<details><summary>" + tr("Measured elements and gaps") + "</summary>")
            for key, metric in metrics.items():
                for target, score in metric["details"].items():
                    label = f"[L{target}]({url}#L{target})" if isinstance(target, int) else f"`{target}`"
                    value = f"{score[0]}/{score[1]}" if key == "branch" else ("hit" if score else "miss")
                    text.append(f"- {tr(key)} · {label} · {tr(value)}")
            text.append("</details>")
        if not runs:
            text.append(tr("No execution data recorded."))
    if not result:
        return ""
    (out / "technical.md").write_text("\n\n".join(text) + "\n", encoding="utf-8")
    (out / "technical.json").write_text(json.dumps(result, indent=2) + "\n")
    return " · ".join([f'[{tr("Java analysis")}](technical.md)', f'[{tr("Data")}](technical.json)', *summaries])
