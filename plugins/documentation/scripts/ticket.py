"""Collect local ticket evidence. Keep the invocation directory unchanged across phases."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from difflib import SequenceMatcher
from hashlib import file_digest, sha256
import json
import os
import platform
from pathlib import Path
import re
import common
from journal_text import translator
import technical as java
import subprocess
import sys
import tempfile
import time
from urllib.parse import quote
from urllib.request import url2pathname
import xml.etree.ElementTree as ET

JOURNAL_VERSION = 1

SECTIONS = ("review_points", "decisions", "behavior", "files", "architecture",
            "tests", "coverage", "findings", "product_documentation", "repositories")


def git(repo, *args):
    return subprocess.check_output(["git", "--no-optional-locks", "-C", repo, *args])


def commit(repo, ref):
    return git(repo, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()


def digest(path):
    if path.is_symlink():
        return "link:" + sha256(os.fsencode(os.readlink(path))).hexdigest()
    if path.is_file():
        with path.open("rb") as stream:
            return file_digest(stream, "sha256").hexdigest()
    if path.exists():
        raise ValueError(f"Inspect directory or special file separately: {path.name}")
    return None


def snapshot(repo, frozen=None):
    if frozen:
        return {"head": frozen, "local": None, "fingerprint": frozen}
    head = commit(repo, "HEAD")
    status = git(repo, "status", "--porcelain=v1", "--no-renames", "-z", "-uall")
    local = {os.fsdecode(s[3:]): s[:2].decode() for s in status.split(b"\0") if s}
    total = sha256(head.encode() + status)
    # Include staged and unstaged bytes, even when porcelain status is unchanged.
    for flags in (["--cached"], []):
        total.update(git(repo, "diff", "--no-ext-diff", "--no-textconv", "--binary", *flags))
    files = {name: digest(repo / name) for name in local}
    total.update(json.dumps(files, sort_keys=True).encode())
    return {"head": head, "local": local, "files": files, "fingerprint": total.hexdigest()}


def line_ids(path):
    if path.is_symlink():
        raise ValueError("Select regular text files for line comparison")
    if not path.exists():
        return []
    with path.open("rb") as f:
        return [sha256(line).hexdigest() for line in f]


def changes(repo, initial, event, tracked):
    """Compare visible file content to the actual start, including pre-existing edits."""
    current = event["snapshot"]
    delta = {}
    names = set(initial["files"]) | set(current["files"]) | {r[2] for r in event["committed"]}
    for name in sorted(names):
        if name in initial["files"]:
            before = initial["files"][name]
        else:
            blob = initial["head"] + ":" + name
            before = (sha256(git(repo, "show", blob)).hexdigest()
                      if git(repo, "ls-tree", "-z", initial["head"], "--", ":(literal)" + name) else None)
        after = digest(repo / name)
        if before == after:
            continue
        row = dict(before=before, after=after, preexisting=name in initial["files"])
        if name in tracked:
            diff = SequenceMatcher(None, tracked[name], line_ids(repo / name), autojunk=False)
            edits = [(i, j, k, end) for op, i, j, k, end in diff.get_opcodes() if op != "equal"]
            row.update(added=sum(end-k for i,j,k,end in edits), removed=sum(j-i for i,j,k,end in edits),
                       ranges=[[k+1, end] for i,j,k,end in edits if k < end])
        delta[name] = row
    return delta


def inventory(repo, base, head):
    git(repo, "merge-base", "--is-ancestor", base, head)
    rows = git(repo, "diff", "--no-ext-diff", "--no-textconv", "--no-renames",
               "--numstat", "-z", base, head).decode().split("\0")
    return [row.split("\t", 2) for row in rows if row]


def reports(folder):
    if not folder:
        return {}
    return {f: (f.stat().st_mtime_ns, sha256(f.read_bytes()).digest())
            for f in folder.glob("TEST-*.xml") if f.is_file() and not f.is_symlink()}


def junit(folder, before):
    counts = dict(tests=0, failures=0, errors=0, skipped=0)
    for path, stamp in reports(folder).items():
        if before.get(path) == stamp:
            continue
        try:
            root = ET.parse(path).getroot()
        except (OSError, ET.ParseError):
            return "Unreadable JUnit XML"
        for case in root.iter("testcase"):
            counts["tests"] += 1
            for tag in ("failure", "error", "skipped"):
                if case.find(tag) is not None:
                    counts[tag if tag == "skipped" else tag + "s"] += 1
    return json.dumps(counts) if counts["tests"] else "No fresh JUnit cases"


def artifacts(repo, args):
    """Hash explicit inputs and the expected class files or jars before launch."""
    for name in args.artifact:
        path = (repo / name).resolve()
        yield dict(path=os.path.relpath(path, repo), sha256=digest(path))
    for cls, origin in args.loaded_class:
        if not re.fullmatch(r"[\w$]+(?:\.[\w$]+)*", cls):
            raise ValueError("Expected a fully qualified class name")
        root = (repo / origin).resolve()
        path = root / (cls.replace(".", "/") + ".class") if root.is_dir() else root
        yield dict(path=os.path.relpath(path, repo), sha256=digest(path),
                   java_class=cls, origin=os.path.relpath(root, repo))


def verify_artifacts(repo, items, log):
    origins = {}
    watched = {item["java_class"] for item in items if "java_class" in item}
    if log.exists():
        with log.open(errors="replace") as stream:
            for line in stream:
                match = re.search(r"\[class,load\] (\S+) source: file:(.+)$", line)
                if match and match[1] in watched:
                    path = Path(url2pathname(match[2])).resolve()
                    origins.setdefault(match[1], set()).add(os.path.relpath(path, repo))
    for item in items:
        if "java_class" in item:
            item["loaded_from"] = sorted(origins.get(item["java_class"], ()))
        item["stable"] = bool(item["sha256"]) and item["sha256"] == digest(repo / item["path"])


def verdict(run):
    for item in run["artifacts"]:
        if not item["stable"]:
            return "invalid", "Artifact missing or changed during execution"
        if "java_class" in item and item["loaded_from"] != [item["origin"]]:
            return "invalid", "Expected class origin not verified for " + item["java_class"]
    if not run["stable"]:
        return "invalid", "Checkout changed during execution"
    if run.get("launch_error"):
        return "invalid", "Command could not start"
    if run.get("expected"):
        if run["exit"] > 0 and run["matched"]:
            return "expected-failure", "Observed predeclared diagnostic and nonzero exit"
        return "failed", "Expected failure did not match"
    if run["exit"]:
        return "failed", "Nonzero exit"
    if "junit" in run:
        try:
            counts = json.loads(run["junit"])
        except ValueError:
            return "inconclusive", run["junit"]
        if counts["errors"] or counts["failures"]:
            return "failed", "JUnit reported failures or errors"
        if counts["skipped"] == counts["tests"]:
            return "inconclusive", "All cases skipped"
    return "passed", "Exit zero and requested evidence checks satisfied"


def instrument(mode, cmd, destination, env):
    """Instrument one launcher or a single-fork Surefire command with the cached agent."""
    agent = java.library("jacoco-agent")
    if any(ch in str(destination) or ch in str(agent) for ch in [",", '"', "\n"]):
        raise ValueError("Check local JaCoCo 0.8.16 and the execution file path")
    if any("jacoco" in arg.lower() for arg in [*cmd, env.get("JAVA_TOOL_OPTIONS",""), env.get("JDK_JAVA_OPTIONS","")]):
        raise ValueError("JaCoCo options already present. Use manual --jacoco FILE")
    option = f"-javaagent:{agent}=append=false,destfile={destination}"
    if mode == "maven":
        if Path(cmd[0]).name.lower() not in ("mvn", "mvnw", "mvn.cmd", "mvnw.cmd") or any(arg.startswith("-DargLine") for arg in cmd):
            raise ValueError("Use a Maven test command without an existing argLine")
        return [*cmd, '-DargLine="' + option + '"']
    env["JAVA_TOOL_OPTIONS"] = env.get("JAVA_TOOL_OPTIONS", "") + f' "{option}"'
    return cmd


def check(args, cmd, repo):
    folder = repo / args.junit if args.junit else None
    if folder and not folder.resolve().is_relative_to(repo):
        raise ValueError("JUnit directory must be inside the checkout")
    before = reports(folder)
    source = snapshot(repo)
    items = list(artifacts(repo, args))
    result = dict(label=args.check, artifacts=items, source=source,
                  platform=f"{platform.system()} {platform.machine()}")
    with tempfile.TemporaryDirectory() as temp:
        log = Path(temp) / "classes.log"
        env = os.environ.copy()
        if args.instrument:
            cmd = instrument(args.instrument, cmd, args.jacoco.resolve(), env)
        if args.loaded_class:
            env["JAVA_TOOL_OPTIONS"] = (env.get("JAVA_TOOL_OPTIONS", "") +
                                        f' "-Xlog:class+load=info:file={log}"')
        start = time.monotonic()
        try:
            with subprocess.Popen(cmd, cwd=repo, env=env, stdout=subprocess.PIPE if args.expect_failure else None,
                                  stderr=subprocess.STDOUT if args.expect_failure else None) as proc:
                if args.expect_failure:
                    result.update(expected=args.expect_failure, matched=False)
                    for line in proc.stdout:
                        sys.stdout.buffer.write(line)
                        if args.expect_failure.encode() in line:
                            result["matched"] = True
                result["exit"] = proc.wait()
        except OSError as exc:
            print(f"Check could not start: {exc.strerror}", file=sys.stderr)
            result.update(exit=127, launch_error=True)
        result["seconds"] = round(time.monotonic()-start, 3)
        verify_artifacts(repo, items, log)
    result["stable"] = source == snapshot(repo)
    if folder:
        result["junit"] = junit(folder, before)
    result["status"], result["reason"] = verdict(result)
    return result


def relative(file, out):
    return quote(Path(os.path.relpath(file, out)).as_posix())


def line_link(path, start, end):
    label = f"L{start}" if start == end else f"L{start}–{end}"
    if path.lower().endswith(".md"):
        return f"[{label}]({path})"
    anchor = f"L{start}" if start == end else f"L{start}-L{end}"
    return f"[{label}]({path}#{anchor})"


def timeline(state):
    tr = translator(state["settings"])
    de = state["settings"].get("documentation", {}).get("language") == "de"
    lines = ["# " + tr("Ticket evidence by phase"),
             f'[{tr("Review")}](review.md) · [{tr("Raw journal")}](journal.json)']
    if state["result"]:
        lines.append("**Rückblick.** Die Zeitangaben betreffen die Rekonstruktion. Der ursprüngliche Ablauf ist unbekannt."
                     if de else "**Retrospective.** Times refer to this reconstruction. "
                     "The implementation timeline is unknown.")
    for i, event in enumerate(state["events"], 1):
        snap = event["snapshot"]
        lines.append(f'## {i} · {event["phase"]} · {snap["head"][:7]}')
        lines.append(f'{event["time"]} · {len(event["committed"])} {tr("committed paths since base")}')
        if snap["local"] is not None:
            lines.append(f'{len(snap["local"])} {tr("local paths")} · {tr("snapshot")} `{snap["fingerprint"][:12]}`')
        if event.get("delta"):
            lines.append(tr("Changed since start") + " · " + " · ".join(
                name + (f' (+{row["added"]} / −{row["removed"]})' if "added" in row else "")
                for name, row in event["delta"].items()))
        if event.get("rules"):
            lines.append(tr("Rules in focus") + " · " + ", ".join(event["rules"]))
        if "check" in event:
            run = event["check"]
            lines.append(f'{tr("Check")} · {run["label"]} · {tr("exit")} {run["exit"]} · {run["seconds"]} s · '
                         f'**{run.get("status", "unclassified")}** · {tr(run.get("reason", ""))}')
            for item in run.get("artifacts", []):
                if "java_class" in item:
                    lines.append(f'`{item["java_class"]}` · ' +
                                 (", ".join(item["loaded_from"]) or tr("unverified")) +
                                 f' · `{(item["sha256"] or "missing")[:12]}`')
        if "assessment" in event:
            a = event["assessment"]
            lines.append(f'{tr("Event")} {a["event"]} {tr("reassessed")} · {a["status"]} · {a["reason"]}')
        if event.get("notes"):
            lines.append(tr("Evidence recorded") + " · " + " · ".join(n["id"] for n in event["notes"]))
            for n in event["notes"]:
                if n["section"] == "decisions":
                    lines.append(f'**{n["id"]}** {n["summary"]}')
    return "\n\n".join(lines) + "\n"


def render(state, settings, out):
    tr = translator(settings)
    de = settings.get("documentation", {}).get("language") == "de"
    events = state["events"]
    last = events[-1]
    snap = last["snapshot"]
    notes = {}
    for event in events:
        for note in event.get("notes", []):
            notes[note["section"], note["id"]] = (note, event["snapshot"]["fingerprint"])
    prefs = settings["review"]
    base, head = state["base"], snap["head"]
    mode = tr("Historical reconstruction") if state["result"] else tr("Live draft")
    comparison = f"{base[:7]} → {head[:7]}"
    if not state["result"] and base == head:
        comparison = (f'{tr("Git base")} {base[:7]} · {tr("snapshots")} '
                      f'{events[0]["snapshot"]["fingerprint"][:12]} → {snap["fingerprint"][:12]}')
    lines = [f'# {Path(state["ticket"]).stem} · {Path(state["repo"]).resolve().name}',
             f'**{tr("Review open")} · {mode} · {comparison}**',
             f'[Ticket]({relative(state["ticket"], out)}) · [{tr("Timeline")}](timeline.md) · [Journal](journal.json) · '
             + " · ".join(dict.fromkeys(r for e in events for r in e.get("rules", [])))]
    if sha256(Path(state["ticket"]).read_bytes()).hexdigest() != state["ticket_digest"]:
        lines.append("**Tickettext seit Beginn geändert. Umfang und Abnahmekriterien erneut prüfen.**"
                     if de else "**Ticket text changed since start. Check scope and acceptance again.**")
    if snap["local"] or events[0]["snapshot"]["local"]:
        lines.append("**Zuordnung prüfen.** Lokale Änderungen am Anfang oder jetzt werden getrennt von Git-Änderungen aufgeführt."
                     if de else "**Check attribution.** Local changes exist now or existed at start. "
                     "The inventory separates committed changes from local paths.")
    if state["result"]:
        lines.append("Lokale Änderungen bleiben außen vor. Die Zeitangaben betreffen die Rekonstruktion. Historische Testläufe sind unbekannt."
                     if de else "Local edits are excluded. Event times describe this reconstruction. Historical test runs are unknown.")
    checks = []
    overrides = {e["assessment"]["event"]: e["assessment"] for e in events if "assessment" in e}
    for number, event in enumerate(events, 1):
        if "check" not in event:
            continue
        c = event["check"]
        assessment = overrides.get(number, c)
        verdict_text = assessment.get("status", "unclassified")
        evidence = []
        stale = False
        for item in c.get("artifacts", []):
            stale |= item["sha256"] != digest(Path(state["repo"]) / item["path"])
            origin = ""
            if "java_class" in item:
                origin = " · " + tr("loaded from") + " " + (", ".join(item["loaded_from"]) or tr("unverified"))
            evidence.append(f'  - `{item["path"]}` · `{(item["sha256"] or "missing")[:12]}`{origin}')
        if not c["stable"]:
            status = "inputs changed during run"
        elif stale:
            status = "stale · artifact changed"
        elif c["source"]["fingerprint"] != snap["fingerprint"]:
            status = "stale · different snapshot"
        else:
            status = "matching snapshot"
        if state["result"]:
            status = "present-day check only" + ("" if c["stable"] else " · inputs changed")
        last.setdefault("assessments", {})[str(number)] = {
            "status": "stale" if status.startswith("stale") else verdict_text,
            "verdict": verdict_text, "freshness": status, "reason": assessment.get("reason", "")}
        checks.append(f'- {number} · **{verdict_text}** · {c["label"]} · {c["platform"]} · {tr("exit")} {c["exit"]} · {c["seconds"]} s · '
                      f'{c["source"]["head"][:7]} · {tr(status)}' +
                      (" · " + (tr(assessment["reason"]) if assessment is c else assessment["reason"]) if "reason" in assessment else "") +
                      (f' · `{c["junit"]}`' if "junit" in c else ""))
        checks.extend(evidence)
    for section in SECTIONS:
        profile = prefs["presentation.sections." + section]["value"]
        lines.append("## " + tr(section.replace("_", " ").capitalize()))
        entries = [(n, fp) for (key, _), (n, fp) in notes.items() if key == section]
        for n, fp in entries:
            warning = " **" + tr("Recheck at current snapshot.") + "**" if fp != snap["fingerprint"] else ""
            lines.append(f'**{n["id"]}**{warning} {n["summary"]}')
            detail = n.get("detail")
            if detail and profile == "C":
                lines.append(f'<details>\n<summary>{tr("Evidence for")} {n["id"]}</summary>\n\n{detail}\n\n</details>')
            elif detail and profile == "B":
                lines.append(detail)
        if section == "files":
            if "delta" in last:
                rows = []
                for name, row in last["delta"].items():
                    count = f' +{row["added"]} / −{row["removed"]}' if "added" in row else ""
                    label = tr("pre-existing edit") if row["preexisting"] else tr("clean at start")
                    path = relative(Path(state["repo"]) / name, out)
                    links = " · ".join(line_link(path, a, b) for a, b in row.get("ranges", []))
                    rows.append(f"- `{name}`{count} · {label}" + (" · " + links if links else ""))
                lines.append("**" + tr("Content changes since start") + "**\n\n" + ("\n".join(rows) or tr("None")))
            paths = [f'- `{path}` +{a} / −{d}' for a, d, path in last["committed"]]
            lines.append("**" + tr("Committed paths") + "**\n\n" + ("\n".join(paths) or tr("None")))
            for title, local in (("Pre-existing", events[0]["snapshot"]["local"]),
                                 ("Current", snap["local"])):
                if local:
                    lines.append(f"**{tr(title)} {tr('local paths')} · Git XY**\n\n" +
                                 "\n".join(f"- `{xy}` `{p}`" for p, xy in local.items()))
        elif section == "tests":
            if checks and not state["result"]:
                counts = Counter(a["status"] for a in last["assessments"].values())
                lines.append("**" + tr("At review") + "** · " + " · ".join(f"{n} {s}" for s,n in sorted(counts.items())))
            body = "\n".join(checks) or tr("No checks recorded by this journal.")
            if checks and profile == "C" and not state["result"]:
                body = "<details>\n<summary>" + tr("Runs, artifacts and reasons") + "</summary>\n\n" + body + "\n\n</details>"
            lines.append(body)
        elif section == "repositories":
            commits = last["commits"]
            lines.append(f"`{base}` → `{head}` · {len(commits)} {tr('commits in range')}")
        elif not entries:
            lines.append(tr("Pending assessment."))
    lines.append("## " + tr("Effective settings"))
    lines.append("\n".join(f'- `{k}` · {v["value"]} · {v["source"]}' for k, v in prefs.items()))
    return "\n\n".join(lines) + "\n"


def load_journal(path):
    """Recognize the original unversioned structure before attempting a resume."""
    message = ("Incompatible journal. Keep the original and migrate to a new journal "
               "using the steps in references/journal.md.")
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
        required = {"repo", "ticket", "ticket_digest", "settings", "base", "result", "events"}
        if (not isinstance(state, dict) or not required <= state.keys()
                or state.get("version", JOURNAL_VERSION) != JOURNAL_VERSION
                or not state["settings"]["repo"] or not state["events"]
                or state["events"][0]["phase"] != "start"
                or not state["result"] and "tracked" not in state):
            raise ValueError(message)
    except (ValueError, KeyError, TypeError, IndexError) as error:
        raise ValueError(message) from error
    return state


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    phases = parser.add_subparsers(dest="phase", required=True)
    start, update, review = [phases.add_parser(p) for p in ("start", "update", "review")]
    for phase in (start, update, review):
        phase.add_argument("out", type=Path)
    start.add_argument("--repo", type=Path, required=True)
    start.add_argument("--ticket", type=Path, required=True)
    start.add_argument("--rule", action="append", required=True)
    update.add_argument("--rule", action="append", default=[])
    start.add_argument("--base")
    start.add_argument("--result")
    start.add_argument("--settings", type=Path, required=True)
    start.add_argument("--track", action="append", default=[], metavar="TEXT_FILE")
    update.add_argument("--note", nargs=3, metavar=("SECTION", "ID", "TEXT"))
    update.add_argument("--notes", type=Path, help="Import reviewed Markdown notes from JSON")
    update.add_argument("--check")
    update.add_argument("--junit")
    update.add_argument("--jacoco", type=Path, help="Fresh JaCoCo destination written by this command")
    update.add_argument("--instrument", choices=["java", "maven"], help="Automatically instrument a single JVM or Surefire fork")
    update.add_argument("--artifact", action="append", default=[], metavar="FILE")
    update.add_argument("--loaded-class", nargs=2, action="append", default=[], metavar=("NAME", "DIR_OR_JAR"))
    update.add_argument("--expect-failure", metavar="LITERAL")
    update.add_argument("--assess", nargs=3, metavar=("EVENT", "STATUS", "REASON"))
    review.add_argument("--compact-settings", type=Path)
    split = argv.index("--") if "--" in argv else len(argv)
    args, cmd = parser.parse_args(argv[:split]), argv[split+1:]
    if bool(cmd) != bool(getattr(args, "check", None)) or (getattr(args, "junit", None) and not cmd):
        parser.error("Use update --check LABEL [--junit DIR] -- COMMAND ...")
    if args.phase == "update" and not cmd and (args.artifact or args.loaded_class or args.expect_failure or args.jacoco or args.instrument):
        parser.error("Evidence options need a check command")
    if args.out.is_symlink():
        parser.error("Use a dedicated directory, not a linked journal")
    out = args.out.resolve()
    journal = out / "journal.json"
    if journal.is_symlink():
        parser.error("Refusing to follow a linked journal")
    if args.phase == "start":
        if journal.exists() or bool(args.base) != bool(args.result):
            parser.error("Use a new journal and supply both historical revisions or neither")
        repo = args.repo.resolve()
        base = commit(repo, args.base or "HEAD")
        state = dict(version=JOURNAL_VERSION, repo=os.path.relpath(repo), ticket=os.path.relpath(args.ticket),
                     ticket_digest=sha256(args.ticket.read_bytes()).hexdigest(),
                     base=base, result=commit(repo, args.result) if args.result else None,
                     settings=json.loads(args.settings.read_text(encoding="utf-8")), events=[])
        if Path(state["settings"].get("repo",repo)).resolve() != repo:
            parser.error("Use settings for this checkout")
    else:
        state = load_journal(journal)
        repo = Path(state["repo"]).resolve()
        if Path(state["settings"]["repo"]).resolve() != repo:
            parser.error("Resume this journal in its original checkout and invocation directory")
    common.check_output(repo, args.out)
    if Path(git(repo, "rev-parse", "--show-toplevel").decode().strip()).resolve() != repo:
        parser.error("Expected the Git checkout root")

    event = dict(phase=args.phase, time=datetime.now(timezone.utc).isoformat())
    if args.phase != "review":
        event["rules"] = args.rule
    if args.phase == "update":
        if args.assess:
            number, status, reason = args.assess
            if (not number.isdecimal() or not 1 <= int(number) <= len(state["events"])
                    or "check" not in state["events"][int(number)-1]
                    or status not in ("invalid", "inconclusive") or not reason.strip()):
                parser.error("Assess a prior check as invalid or inconclusive with a reason")
            event["assessment"] = dict(event=int(number), status=status, reason=reason)
        notes = json.loads(args.notes.read_text(encoding="utf-8")) if args.notes else []
        if args.note:
            section, key, text = args.note
            notes.append(dict(section=section, id=key, summary=text))
        for note in notes:
            if note["section"] not in SECTIONS or not note["id"] or not note["summary"]:
                parser.error("Invalid evidence note")
        event["notes"] = notes
        if cmd:
            if args.instrument:
                if args.jacoco:
                    parser.error("Choose either automatic instrumentation or manual --jacoco")
                args.jacoco = out / f"run-{len(state['events'])+1}.exec"
            if args.jacoco:
                path = args.jacoco.resolve()
                if path.exists() or not path.is_relative_to(out) or not any(
                        key.endswith("_coverage") for key in java.flags(state)):
                    parser.error("Use a new execution file under OUT and enable at least one coverage metric")
                inputs = java.collect(state, repo)
            event["check"] = check(args, cmd, repo)
            if args.jacoco:
                event["check"]["jacoco"] = dict(path=str(path), digest=digest(path), mode=args.instrument or "manual",
                                               binary=inputs if inputs == java.collect(state, repo) else {})
                if not digest(path) and event["check"]["status"] == "passed":
                    event["check"].update(status="inconclusive", reason="No JaCoCo execution file")
    frozen = state["result"]
    if frozen and args.phase == "start":
        frozen = state["base"]
    event["snapshot"] = snapshot(repo, frozen)
    event["committed"] = inventory(repo, state["base"], event["snapshot"]["head"])
    event["commits"] = git(repo, "rev-list", state["base"] + ".." +
                           event["snapshot"]["head"]).decode().splitlines()
    if not frozen and args.phase == "start":
        state["tracked"] = {}
        for name in args.track:
            path = repo / name
            if not path.resolve().is_relative_to(repo) or (path.exists() and not path.is_file()) or path.is_symlink():
                parser.error("Track a text file or planned file path in the checkout")
            state["tracked"][Path(os.path.relpath(path, repo)).as_posix()] = line_ids(path)
        state["java"] = java.baseline(state, repo)
    if not frozen and state["events"] and "files" in state["events"][0]["snapshot"]:
        event["delta"] = changes(repo, state["events"][0]["snapshot"], event, state["tracked"])
    state["events"].append(event)
    out.mkdir(parents=True, exist_ok=True)
    if args.phase == "review":
        names = ("review.md", "compact.md", "timeline.md", "technical.md", "technical.json")
        for name in names:
            if digest(out / name) not in (None, state.get("generated", {}).get(name)):
                parser.error(f"Existing or edited output {name}. Preserve it outside the journal before regenerating.")
        profiles = {"review.md": state["settings"]}
        if args.compact_settings:
            compact = json.loads(args.compact_settings.read_text(encoding="utf-8"))
            for key in ("traceability.mode", "test_gaps.mode", *(
                    k for k in state["settings"]["review"] if k.startswith("analysis."))):
                if compact["review"][key]["value"] != state["settings"]["review"][key]["value"]:
                    parser.error("A layout comparison must preserve the analysis modes")
            profiles["compact.md"] = compact
        summary = None
        for filename, settings in profiles.items():
            body = render(state, settings, out)
            if summary is None:
                summary = java.report(state, repo, out)
            if summary:
                heading = "\n## " + translator(settings)("Architecture") + "\n"
                body = body.replace(heading, heading + "\n" + summary + "\n", 1)
            (out / filename).write_text(body, encoding="utf-8")
        (out / "timeline.md").write_text(timeline(state), encoding="utf-8")
        fresh = {*profiles, "timeline.md"}
        if summary:
            fresh.update(("technical.md", "technical.json"))
        for name in set(names) - fresh:
            (out / name).unlink(missing_ok=True)
        state["generated"] = {name:digest(out / name) for name in sorted(fresh)}
    with tempfile.NamedTemporaryFile("w", dir=out, encoding="utf-8", delete=False) as tmp:
        json.dump(state, tmp, indent=2, ensure_ascii=False)
        tmp.write("\n")
    Path(tmp.name).replace(journal)
    print(args.phase, event["snapshot"]["head"][:7], len(event["committed"]), "committed paths", out)
    if "delta" in event:
        print("Changed since start:", ", ".join(event["delta"]) or "none")
    if "check" in event:
        c = event["check"]
        print(c["status"], c["reason"])
        return c["exit"] or int(c["status"] in ("failed", "invalid"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
