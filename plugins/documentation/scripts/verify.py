"""Check source links, reviewed outcomes, open decisions and optional ticket records."""
from collections import Counter
import common as c
from pathlib import Path
import ticket
import product
from urllib.parse import urlsplit, unquote

STATES = ("Complete", "Partial", "Missing", "Unassessed")


def journal_issues(path, scopes):
    state = c.json.loads(path.read_text(encoding="utf-8"))
    last = state["events"][-1]
    c.require(Path(state["repo"]).resolve() == c.ROOT and state["settings"] == c.SETTINGS,
              "Use the same Project and settings as the journal")
    c.require(last["phase"] == "review", "Refresh the ticket review first")
    if state["result"]:
        yield "Historical evidence cannot close a current review"
        return
    if ticket.snapshot(c.ROOT)["fingerprint"] != last["snapshot"]["fingerprint"]:
        yield "The reviewed checkout has changed"
    if ticket.digest(Path(state["ticket"])) != state["ticket_digest"]:
        yield "Reconcile the changed ticket text"
    current = {}
    passes = 0
    for i, event in enumerate(state["events"], 1):
        for rule in event.get("rules", []):
            if rule.split("/")[0] not in scopes:
                yield f"Check unmapped scope {rule}"
        for note in event.get("notes", []):
            current[note["section"],note["id"]] = event["snapshot"]["fingerprint"]
        if "check" not in event:
            continue
        result = last["assessments"][str(i)]
        if result["status"] == "stale":
            continue
        if result["status"] == "passed":
            passes += 1
        elif result["status"] != "expected-failure":
            yield f"Check {i} is {result['status']}"
        for item in event["check"]["artifacts"]:
            if ticket.digest(c.ROOT / item["path"]) != item["sha256"]:
                yield f"Check {i} artifact changed"
    if not passes:
        yield "No passing check for the current snapshot"
    for section in ("decisions", "behavior", "tests", "product_documentation"):
        if not any(key == section for key, _ in current):
            yield f"Missing assessment for {section}"
    for axis in ("Standards", "Spec"):
        if ("findings", axis) not in current:
            yield f"Missing {axis} review"
    for (section, name), fp in current.items():
        if fp != last["snapshot"]["fingerprint"]:
            yield f"Reassess {section}/{name} against the current snapshot"


def reference(value, out, inputs):
    """Validate local evidence and include its bytes in build freshness checks."""
    u = urlsplit(value)
    if u.scheme == "https" and u.netloc:
        return value
    filename, _, anchor = value.partition("#")
    drive = Path(filename).drive
    c.require((not u.scheme or bool(drive)) and not u.netloc and not u.query and filename,
              f"Invalid evidence URL {value}")
    path = Path(unquote(filename)).resolve(strict=True)
    c.require(path.is_file() and (path.is_relative_to(Path.cwd()) or path.is_relative_to(c.ROOT)),
              f"Evidence outside the project or working directory: {value}")
    anchor = unquote(anchor)
    if anchor:
        if path.suffix == ".md":
            c.section(path, anchor)
        else:
            span = c.re.fullmatch(r"L(\d+)(?:-L(\d+))?", anchor)
            c.require(span and 0 < int(span[1]) <= int(span[2] or span[1]) <= len(path.read_bytes().splitlines()),
                      f"Invalid line reference {value}")
    inputs.add(path)
    return c.local(path, out, anchor)


def gap_tickets(directory, results):
    """Match the current Project's reviewed gaps to local tracker headers."""
    directory = directory.resolve(strict=True)
    c.require(directory.is_dir(), f"Expected a ticket directory at {directory}")
    links, numbers = {}, set()
    project = c.ROOT.name
    for path in sorted(directory.glob("*.md")):
        c.require(path.is_file() and not path.is_symlink(), f"Expected a regular ticket file at {path}")
        fields = {}
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("##"):
                break
            name, sep, value = line.partition(":")
            if sep and name in ("Project", "Outcome", "Evidence status", "Status"):
                fields.setdefault(name, []).append(value.strip())
        if not ({"Outcome", "Evidence status"} & fields.keys()):
            continue
        c.require(len(fields.get("Project", [])) == 1 and fields["Project"][0],
                  f"Expected one Project in {path}")
        if fields["Project"][0] != project:
            continue
        for name in ("Outcome", "Evidence status", "Status"):
            c.require(len(fields.get(name, [])) == 1 and fields[name][0], f"Expected one {name} in {path}")
        match = c.re.fullmatch(r"([0-9]{2,})-.+\.md", path.name)
        c.require(match and int(match[1]) > 0, f"Use NN-slug.md for {path}")
        number = int(match[1])
        c.require(number not in numbers, f"Duplicate ticket number {number} in {path}")
        numbers.add(number)
        key, evidence, status = (fields[name][0] for name in ("Outcome", "Evidence status", "Status"))
        c.require(key in results, f"Unknown outcome {key} for {project} in {path}")
        c.require(key not in links, f"Duplicate ticket for {key} in {path} and {links.get(key)}")
        c.require(status in ("open", "claimed", "resolved"), f"Invalid Status {status} in {path}")
        c.require(evidence in STATES[1:], f"Invalid Evidence status {evidence} in {path}")
        current = results[key]["status"]
        if current != "Complete":
            c.require(status != "resolved", f"Reopen {path} for {key} · {current}")
            c.require(evidence == current, f"Expected Evidence status {current} for {key} in {path}")
        links[key] = path
    missing = sorted(k for k, item in results.items() if item["status"] != "Complete" and k not in links)
    c.require(not missing, f"Missing tickets for {project} in {directory} · {', '.join(missing)}")
    return links


def main(argv):
    parser = c.inputs(__doc__)
    parser.add_argument("--outcomes", type=Path, help="Reviewed assessment JSON")
    parser.add_argument("--journal", type=Path)
    parser.add_argument("--tickets", type=Path, metavar="DIR",
                        help="Require a matching local ticket for each incomplete outcome")
    args = parser.parse_args(argv)
    prefs = c.load(args)
    rules, checks = c.check_sources()
    mode = prefs["test_gaps.mode"]["value"]
    if "assessments" in c.SETTINGS["documentation"]:
        c.require(not args.outcomes, "Edit the product assessments instead of overriding them with --outcomes")
        data = product.assessment()
    else:
        data = c.json.loads(args.outcomes.read_text(encoding="utf-8")) if args.outcomes else {}
    c.require(isinstance(data, dict) and set(data) <= {"outcomes", "decisions", "fingerprint"}, "Unknown evidence fields")
    fingerprint = c.fingerprint()
    c.require(data.get("fingerprint", fingerprint) == fingerprint, "Stale documentation assessment")
    blockers = list(journal_issues(args.journal, rules)) if args.journal else []
    inputs = set()
    de = c.SETTINGS["documentation"].get("language") == "de"
    lines = (["# Dokumentationsprüfung", f"Modus · {mode} · nur geprüfte Nachweise"]
             if de else ["# Documentation verification", f"Mode · {mode} · reviewed evidence only"])
    for key, choice in data.get("decisions", {}).items():
        c.require(choice["status"] in ("open", "decided"), f"Invalid decision {key}")
        if choice["status"] == "open":
            blockers.append(("Offene Produktentscheidung " if de else "Open product decision ") + key)
        else:
            for field in ("owner", "date", "reason", "disposition", "rule", "impact", "record"):
                c.require(str(choice.get(field) or "").strip(), f"Decision {key} needs {field}")
            lines.append(f"[{key} · {choice['disposition']}]({reference(choice['record'], args.out, inputs)})")
    results = {}
    for item in data.get("outcomes", []):
        key = item["id"]
        rule = key.partition("/")[0]
        c.require(rule in rules and c.re.fullmatch(r"[A-Z][A-Z0-9]*-\d+/[\w.-]+", key)
                  and key not in results, f"Unknown or duplicate assessment {key}")
        status = item["status"]
        c.require(status in STATES and item["summary"].strip() and isinstance(item.get("critical",False),bool),
                  f"Check assessment {key}")
        if status in ("Complete", "Partial"):
            c.require(item.get("evidence"), f"Missing evidence for {key}")
        results[key] = item
    for rule in sorted(rules):
        if not any(k.startswith(rule + "/") for k in results):
            key = rule + "/?"
            results[key] = dict(id=key, status="Unassessed", summary="Beobachtbare Ergebnisse festlegen" if de else "Define observable outcomes")
    gaps = product.gap_register(results)
    if gaps:
        lines.append(product.gap_summary(gaps, de))
    links = gap_tickets(args.tickets, results) if args.tickets else {}
    findings = {}
    verification_label = "Prüfung" if de else "Verification"
    evidence_label = "Nachweis" if de else "Evidence"
    for key, item in sorted(results.items()):
        status = item["status"]
        rule = key.split("/")[0]
        dest = c.local(checks[rule][0], args.out, "verification-by-rule")
        lines.append(f"## {key} · {status}\n\n{item['summary']} · [{verification_label}]({dest})")
        if item.get("evidence"):
            lines.append(f"[{evidence_label}]({reference(item['evidence'], args.out, inputs)})")
        if key in links:
            number = links[key].name.partition("-")[0]
            lines.append(f"[Ticket {number}]({c.local(links[key], args.out)})")
        if status == "Complete":
            continue
        gap = gaps.get(key)
        if gap:
            labels = (("Fachlich", "Nachweis", "Ablauf", "Abnahme") if de else
                      ("Functional", "Evidence", "Procedure", "Acceptance"))
            lines.append(" · ".join(f"**{label}** {gap[field]}" for label, field in
                                    zip(labels, ("functional", "evidence", "steps", "acceptance"))))
        if item.get("critical") or status == "Unassessed" or (gap and gap["release"] == "blocking"):
            blockers.append(f"{key} · {status}")
        if mode != "report":
            findings[key] = {"status": status, "critical": item.get("critical",False)}
            if mode == "propose":
                proposal = item.get("proposal") or (
                    f"{key} im vorgesehenen Ausgangszustand auslösen und prüfen, ob Folgendes gilt: {item['summary']}"
                    if de else f"Exercise {key} from the specified initial state and assert {item['summary']}")
                findings[key]["proposal"] = proposal
                lines.append(("Prüfvorschlag · " if de else "Proposed check · ") + proposal)
    inventory = None
    if "junit_sources" in c.SETTINGS["documentation"] or "check_sources" in c.SETTINGS["documentation"]:
        import test_links
        inventory = test_links.review(rules, results, blockers, lines, args.out, de)
    counts = dict(Counter(item["status"] for item in results.values()))
    lines.insert(1, " · ".join(f"{counts.get(s, 0)} {s}" for s in STATES))
    heading = "Hindernisse für die Freigabe" if de else "Review blockers"
    clear = ("Keine formalen Hindernisse erfasst. Die fachliche Prüfung steht noch aus."
             if de else "No structural blocker recorded. Human review remains required.")
    lines.insert(2, f"**{heading}**\n\n" + ("\n".join("- " + v for v in blockers) or clear))
    report = dict(fingerprint=fingerprint, inputs=c.input_hashes([args.journal, args.outcomes, *links.values(), *sorted(inputs)]),
                  outcomes=results, counts=counts, findings=findings,
                  blockers=blockers, decisions=data.get("decisions", {}))
    if gaps:
        report["remaining_checks"] = gaps
        report["check_counts"] = dict(Counter(row["kind"] for row in gaps.values()))
    if inventory is not None:
        report["test_links"] = inventory
    if args.tickets:
        report["tickets"] = {key: str(path) for key, path in links.items()}
    c.write(args.out, {"verification.md": "\n\n".join(lines)+"\n", "verification.json": c.json_text(report)})
    print(f"{len(rules)} Regeln · {counts} · {len(blockers)} Hindernisse" if de else
          f"{len(rules)} rules · {counts} · {len(blockers)} blockers")
    return 2 if blockers else 0
