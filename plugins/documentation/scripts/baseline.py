"""Inventory an existing Project and resume its reviewed documentation work."""
from collections import Counter
from datetime import date
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote, urlsplit

import common as c


VIEWS = ("spec", "implementation", "user", "operations", "verification")
STATES = ("current", "partial", "missing", "unverified", "stale", "inapplicable")
CODE = {".java", ".kt", ".scala", ".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".rs", ".cs",
        ".php", ".cpp", ".swift", ".fxml", ".vue", ".sh", ".html"}
SKIP = {".git", ".idea", "build", "target", "node_modules", ".venv", "dist", "__pycache__", "vendor"}
SIGNAL = re.compile(r'\b(?:new\s+(?:MenuItem|Menu|Tab|Button|MenuButton)|action|add_argument)\s*\("([^"\n]{1,100})"|'
                    r'(@(?:GetMapping|PostMapping|RequestMapping|Path|Scheduled|Command)\b|'
                    r'\bstatic\s+void\s+main\s*\(|\b(?:app|router)\.(?:route|get|post|put|delete)\s*\()')


def text(value):
    return isinstance(value, str) and value.strip()


def hash_value(obj):
    return c.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def snapshot(root):
    """Report Git context even before the initial commit. Per-card digests drive review."""
    cmd = ["git", "--no-optional-locks", "-C", root]
    head = subprocess.run([*cmd, "rev-parse", "--verify", "--quiet", "HEAD"],
                          stdout=subprocess.PIPE, check=False)
    c.require(head.returncode in (0, 1), "Could not read the Git revision")
    revision = head.stdout.decode().strip() or "unborn"
    status = subprocess.check_output([*cmd, "status", "--porcelain=v1", "--no-renames", "-z", "-uall"])
    local = [c.os.fsdecode(item[3:]) for item in status.split(b"\0") if item]
    digest = c.sha256(revision.encode() + status)
    for name in local:
        path = root / name
        if path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root):
            with path.open("rb") as stream:
                for block in iter(lambda: stream.read(65536), b""):
                    digest.update(block)
    return dict(head=revision, local=local, fingerprint=digest.hexdigest())


def files(root, git):
    if git:
        paths = subprocess.check_output(["git", "-C", root, "ls-files", "-z", "--cached", "--others",
                                         "--exclude-standard"]).split(b"\0")
        names = {c.os.fsdecode(item) for item in paths if item}
    else:
        names = set()
        for base, dirs, names_here in c.os.walk(root):
            dirs[:] = [d for d in dirs if d not in SKIP and not d.startswith(".")]
            names.update((Path(base)/f).relative_to(root).as_posix() for f in names_here)
    for name in sorted(names):
        path = root / name
        if not (set(Path(name).parts) & SKIP) and path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root):
            yield name, path


def discover(root, index, git, de):
    """Report leads from both the documentation and implementation, even without an index."""
    candidates, leads, markers = {}, {}, []
    central = c.SETTINGS["documentation"].get("specification")
    continuous = c.SETTINGS["documentation"].get("continuous")
    if continuous:
        import product
        owners = product.contract()[1]
    for name, path in files(root, git):
        suffix = path.suffix.lower()
        if suffix == ".md" and (path == root / "README.md" or path.is_relative_to(index.parent)):
            parts = path.relative_to(index.parent).parts if path.is_relative_to(index.parent) else ()
            owner = parts[1] if (len(parts) >= 3 and parts[0] in ("modules", "topics")
                                 and c.SETTINGS["documentation"].get(parts[0])) else None
            blocks = c.document(path)["blocks"]
            leads[name] = dict(kind="documentation", signals=[])
            section = None
            for i, block in enumerate(blocks):
                if block["t"] != "Header":
                    continue
                inlines = block["c"][2]
                anchor = block["c"][1][0]
                if block["c"][0] <= 2:
                    section = anchor
                title = c.plain(inlines)
                marker = None
                if i+1 < len(blocks) and c.comment(blocks[i+1], "doc"):
                    marker = c.MARKER.fullmatch(blocks[i+1]["c"][1].strip())
                    if not marker:
                        markers.append(f"Ungültige Markierung in {name}#{anchor}" if de else f"Check malformed marker in {name}#{anchor}")
                if (path == root/"README.md" and block["c"][0] in (2,3)) or marker:
                    leads[name]["signals"].append([anchor, title])
                if continuous and marker and i + 2 < len(blocks) and c.comment(blocks[i + 2], "relates"):
                    view = {"task": "user", "implementation": "implementation",
                            "troubleshooting": "operations"}.get(marker[2])
                    if view:
                        for rule in c.RULE.findall(blocks[i + 2]["c"][1]):
                            if rule in owners:
                                candidates.setdefault(owners[rule], {}).setdefault(view, name + "#" + anchor)
                elif marker and not continuous and marker[2] == "task":
                    key = owner or marker[1].split(".")[0]
                    item = candidates.setdefault(key, {})
                    item.setdefault("user",name+"#"+anchor)
                if name == central and block["c"][0] == 3 and section == "functional-specification":
                    candidates.setdefault(anchor, {})["spec"] = name + "#" + anchor
                if not central and anchor == "functional-specification" and path != index:
                    key = path.parent.name if path.stem.lower() == "readme" else path.stem
                    candidate = candidates.setdefault(owner or key, {})
                    if "spec" in candidate:
                        markers.append(("Weitere Spezifikation prüfen" if de else "Review additional specification")
                                       + f" · {name}#{anchor}")
                    else:
                        candidate["spec"] = name + "#" + anchor
            continue
        if suffix not in CODE and path.name not in ("pom.xml","package.json","Cargo.toml","pyproject.toml"):
            continue
        test = bool(re.search(r"(^|/)(tests?|__tests__)/|(?:Test|Tests|_test|\.spec|\.test)\.\w+$|(^|/)test_",name))
        kind = "test" if test else "source" if suffix in CODE else "build"
        signals = []
        if kind == "source" and path.stat().st_size <= 1_000_000:
            for n, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(),1):
                for match in SIGNAL.finditer(line):
                    signals.append([f"L{n}", match[1] or match[2]])
        leads[name] = dict(kind=kind, signals=signals)
    if not candidates:
        # A class or command is a discovery lead, never a confirmed product capability.
        for path, lead in leads.items():
            if lead["kind"] == "source" and lead["signals"]:
                candidates.setdefault(Path(path).stem, {}).setdefault("sources", []).append(path)
        if not candidates:
            candidates["discovery"] = {"sources":[p for p,v in leads.items() if v["kind"]=="source"]}
        markers.append("Keine markierten Funktionen. Vorschläge vor der Bewertung aufteilen oder zusammenfassen." if de else
                       "No tagged capabilities. Split or merge source candidates before recording reviews.")
    rows = []
    used = set()
    for key, values in sorted(candidates.items()):
        slug = re.sub("[^a-z0-9]+","-",key.lower()).strip("-")
        slug = slug or "discovery"
        if slug in used:
            slug += "-" + hash_value(key)[:8]
        used.add(slug)
        if continuous and "spec" in values:
            values["verification"] = c.SETTINGS["documentation"]["assessments"] + "#" + key
        spec = values.get("spec", "").partition("#")[0]
        folder = (root / spec).parent if spec else index.parent / key
        if folder == index.parent:
            folder /= key
            if central:
                for group in ("modules", "topics"):
                    candidate = index.parent / group / key
                    if (candidate / "README.md").is_file():
                        folder = candidate
                        break
        for view, leaf in (("implementation","implementation.md"),("user","guide.md"),("operations","operations.md"),
                           ("verification", "verification.md")):
            path = folder / leaf
            if path.relative_to(root).as_posix() in leads:
                values[view] = path.relative_to(root).as_posix()
        if "operations" in values and "verification" not in values:
            try:
                c.section(root/values["operations"], "verification-by-rule")
                values["verification"] = values["operations"] + "#verification-by-rule"
            except ValueError:
                pass
        rows.append(dict(id=slug, title=key.replace("-"," ").capitalize(), priority=5,
                         tests=[], **{"sources":[], **values}))
    return rows, leads, markers


def toml_rows(group, items, de):
    lines = ["# Vor Änderungen separat kopieren und alle Zuordnungen prüfen." if de else
             "# Copy outside generated output before editing. Review every proposed mapping."]
    for row in items:
        lines.extend(["", f"[[{group}]]"])
        lines.extend(f"{k} = {json.dumps(v,ensure_ascii=False)}" for k,v in row.items())
    return "\n".join(lines)+"\n"


def reference(value, root, out):
    c.require(text(value), "Empty evidence reference")
    u = urlsplit(value)
    raw = Path(unquote(u.path))
    c.require(u.path and not raw.anchor and not (root / raw).is_symlink(), f"Use a Project path {value}")
    path, anchor = c.resolve(root/"README.md", value)
    c.check_link(root/"README.md",value)
    return dict(path=path.relative_to(root).as_posix(), link=c.local(path,out,anchor),
                digest=c.sha256(path.read_bytes()).hexdigest())


def prepare(rows, root, out):
    cards = {}
    for item in rows:
        key = item["id"]
        c.require(re.fullmatch("[a-z0-9][a-z0-9-]*",key) and key not in cards and text(item["title"]),
                  f"Check capability ID or title {key}")
        c.require(set(item) <= {"id","title","priority","sources","tests","questions",*VIEWS},f"Unknown fields in {key}")
        rank = item.get("priority",5)
        c.require(type(rank) is int and 1 <= rank <= 9, f"Use priority 1 to 9 for {key}")
        for field in ("sources","tests","questions"):
            values = item.get(field,[])
            c.require(isinstance(values,list) and all(text(v) for v in values) and len(values)==len(set(values)),
                      f"Invalid {field} for {key}")
        refs = {field:[reference(v,root,out) for v in item.get(field,[])] for field in ("sources","tests")}
        views = {k:reference(item[k],root,out) for k in VIEWS if k in item}
        basis = hash_value([item, [v["digest"] for v in [*refs["sources"], *refs["tests"], *views.values()]]])
        cards[key] = dict(title=item["title"], priority=rank, basis=basis, refs=refs, views=views,
                          questions=item.get("questions",[]))
    return dict(sorted(cards.items(),key=lambda x:(x[1]["priority"],x[0])))


def apply_review(review, card, mode, entries):
    key = review["id"]
    c.require(set(review) <= {"id","basis","summary","questions","owner","decision","date",*VIEWS},
              f"Unknown review fields in {key}")
    c.require(review["basis"] == card["basis"], f"Stale assessment for {key}. Recheck the new sources.")
    c.require(text(review["summary"]), f"Review summary required for {key}")
    questions = review.get("questions",[])
    c.require(isinstance(questions,list) and all(text(q) for q in questions), f"Invalid questions for {key}")
    c.require(set(card["questions"]) <= set(questions),
              f"Keep open plan questions for {key} or update the plan before recording a decision")
    for field in VIEWS:
        status = review[field]
        c.require(status in STATES, f"Unknown {field} state {status}")
        exists = field in card["views"]
        c.require(status == "inapplicable" or (status=="missing") != exists, f"Reconcile {key}/{field} with references")
    prior = set(entries[-1].get("questions",[])) if entries else set()
    if mode == "B" or prior - set(questions) or any(k in review for k in ("owner","decision","date")):
        c.require(all(text(review.get(field)) for field in ("owner","decision","date")),
                  "Guided review or removal of a question needs the user's recorded decision, owner and date")
        date.fromisoformat(review["date"])
    return dict(review, mode=mode)


def progress(cards, history):
    queue, questions, template = [], [], []
    for key, card in cards.items():
        previous = history.get(key, [])
        latest = previous[-1] if previous else None
        valid = latest and latest["basis"] == card["basis"]
        states = {field:latest[field] if valid else
                  ("stale" if previous else "unverified") if field in card["views"] else "missing"
                  for field in VIEWS}
        card["states"] = states
        current = all(status in ("current","inapplicable") for status in states.values())
        if latest:
            card["questions"] = list(dict.fromkeys(card["questions"] + latest.get("questions",[])))
        if valid:
            card["summary"] = latest["summary"]
        questions.extend((key,question) for question in card["questions"])
        if not valid:
            queue.append(key)
        card["status"] = ("recheck" if previous else "pending") if not valid else (
            "decision" if card["questions"] else "reviewed" if current else "gaps")
        template.append(dict(id=key,basis=card["basis"],summary="",questions=card["questions"],**states))
    return queue,questions,template


GERMAN = {
    "current": "aktuell", "partial": "teilweise", "missing": "fehlt",
    "unverified": "ungeprüft", "stale": "veraltet", "inapplicable": "nicht zutreffend",
    "reviewed": "bewertet", "pending": "ausstehend", "recheck": "erneut prüfen",
    "decision": "Entscheidung offen", "gaps": "Lücken", "sources": "Quellen", "tests": "Tests",
    "spec": "Spezifikation", "implementation": "Implementierung", "user": "Anwendung",
    "operations": "Betrieb", "verification": "Nachweise", "documentation": "Dokumentation",
    "source": "Quelltext", "test": "Test", "build": "Build",
}


def render(state, out, root, de):
    def label(key):
        return GERMAN[key] if de else key

    mode, cards, leads = state["mode"], state["capabilities"], state["leads"]
    totals = Counter(card["status"] for card in cards.values())
    views = Counter(status for card in cards.values() for status in card["states"].values())
    mode_line = ("Modus " if de else "Mode ") + mode
    lines = [
        f"# {state['project']} · " + ("Bestandsaufnahme" if de else "Product documentation inventory"),
        f"{mode_line} ({state['mode_source']}) · {state['revision']} · {state['local_paths']} " +
        ("lokale Pfade" if de else "local paths"),
        (f"Funktionen · {len(cards)} insgesamt · " if de else f"Capabilities · {len(cards)} total · ") +
        " · ".join(f"{label(k)} {n}" for k,n in sorted(totals.items())),
        ("Sichten · " if de else "Views · ") + " · ".join(f"{label(k)} {views[k]}" for k in STATES),
        ("Eine fehlende Sicht hat im gewählten Umfang keine Zuordnung. Ein Link allein ist ungeprüft. "
         "Die Zahlen beschreiben den Dokumentationsstand. Die Testabdeckung wird getrennt ermittelt." if de else
         "Missing means no view mapped in this scope. A link alone is unverified. "
         "These counts describe the documentation. Measure test coverage separately."),
        ("[Arbeitsplan und offene Fragen](work.md) · [Maschinenlesbarer Stand](baseline.json)" if de else
         "[Work plan and open questions](work.md) · [Machine-readable state](baseline.json)"),
    ]
    table = [
        "| Funktion | Spezifikation | Implementierung | Anwendung | Betrieb | Nachweise | Status |" if de else
        "| Capability | Spec | Implementation | User | Operations | Verification | Status |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    work = ["# Arbeitsplan" if de else "# Documentation work plan",
            mode_line + (" · [Bestandsaufnahme](inventory.md)" if de else " · [Inventory](inventory.md)")]
    if mode == "A":
        work.append("Nur Bestandsaufnahme. Vorschläge vor der weiteren Bearbeitung prüfen." if de else
                    "Inventory only. Reconcile the candidate list before requesting work.")
    else:
        empty = ("Keine ausstehende Bewertung. Lücken, Fragen und nicht zugeordnete Hinweise prüfen." if de else
                 "No pending assessment. Check gaps, questions and unmapped leads.")
        work.append(("Weiter · " if de else "Next · ") +
                    (", ".join(f"[{key}](#{key})" for key in state["active"]) or empty))
    work += ["## Offene Fragen" if de else "## Open questions",
             *[f"- [{key}](#{key}) · {q}" for key,q in state["questions"]]]
    if not state["questions"]:
        work.append("Keine Fragen erfasst." if de else "None recorded.")
    linked = set()
    for key, card in cards.items():
        cells = []
        for field in VIEWS:
            value = label(card["states"][field])
            if field in card["views"]:
                ref = card["views"][field]
                linked.add(ref["path"])
                value = f"[{value}]({ref['link']})"
            cells.append(value)
        title = card["title"].replace("|","\\|")
        status = label(card["status"])
        table.append(f"| [{title}](work.md#{key}) | " + " | ".join(cells) + f" | {status} |")
        rank = "Priorität" if de else "priority"
        work += [f"## {key}", f"**{title}** · {rank} {card['priority']} · {status}"]
        if key in state["active"]:
            work.append("Aktiv · Normalfall und Fehlerfall verfolgen, fünf Sichten abgleichen und Nachweise erfassen." if de else
                        "Active · Trace the normal and failure paths. Reconcile the five views and record evidence.")
        for field,items in card["refs"].items():
            linked.update(ref["path"] for ref in items)
            if items:
                work.append(label(field).capitalize()+" · "+" · ".join(f"[{Path(r['path']).name}]({r['link']})" for r in items))
        work.append(" · ".join(f"[{label(field)}]({ref['link']})" for field,ref in card["views"].items()) or
                    ("Noch kein Kapitel zugeordnet." if de else "No chapter mapped yet."))
        pending = [label(k) for k,v in card["states"].items() if v not in ("current","inapplicable")]
        work.append(("Offen · " if de else "Outstanding · ") + (", ".join(pending) or
                    ("Keine Sicht beanstandet" if de else "No view flagged")))
        if "summary" in card:
            work.append(card["summary"])
            last = state["history"][key][-1]
            if "decision" in last:
                work.append(("Entscheidung" if de else "Decision") + f" · {last['date']} · {last['owner']} · {last['decision']}")
        work.extend("- " + question for question in card["questions"])
    lines += ["\n".join(table), "## Weitere Hinweise" if de else "## Discovery outside the matrix", *state["warnings"]]
    unmapped = [p for p in leads if p not in linked]
    lines += [f"{len(unmapped)} Dateien ohne direkte Zuordnung. Gemeinsame Infrastruktur und weitere Funktionen prüfen." if de else
              f"{len(unmapped)} files without a direct mapping. Check shared infrastructure and unclassified behavior.",
              *[f"- [{p}]({c.local(root/p,out)}) · {label(leads[p]['kind'])}" for p in unmapped],
              "## Einstiegspunkte und Dokumentationshinweise" if de else "## Entry points and documentation leads",
              "Auch übersehene oder deaktivierte Funktionen prüfen. Treffer sind Hinweise." if de else
              "Check for missed or disabled features. Matches are heuristic."]
    for path,lead in leads.items():
        if lead["signals"]:
            lines.append(f"- [{path}]({c.local(root/path,out)}) · " + " · ".join(
                f"[{title.replace('[','(').replace(']',')')}]({c.local(root/path,out,anchor)})" for anchor,title in lead["signals"]))
    return "\n\n".join(lines)+"\n", "\n\n".join(work)+"\n"


def main(argv):
    parser = c.inputs(__doc__)
    parser.add_argument("--plan",type=Path,help="Reviewed Project-relative capability mappings in TOML")
    parser.add_argument("--mode",choices=list("ABC"), help="Override the run for this invocation")
    parser.add_argument("--record",type=Path,help="TOML review entries bound to the current source digests")
    parser.add_argument("--limit",type=int,help="Limit the active C batch for a bounded exercise")
    args = parser.parse_args(argv)
    prefs = c.load(args, allow_missing_index=True)
    root, index = c.ROOT, c.INDEX
    pref = prefs.get("baseline.mode",dict(value="C",source="built-in"))
    mode = args.mode or pref["value"]
    c.require(mode in ("A","B","C"),"Expected baseline mode A, B or C")
    c.require(args.limit is None or (mode=="C" and args.limit>0), "Use a positive --limit only with C")
    out = args.out.resolve()
    git = (root/".git").exists()
    c.require(git or not out.is_relative_to(root), "Keep output outside an unversioned Project")
    statefile = out/"baseline.json"
    c.require(not statefile.is_symlink(),"Do not follow a linked journal")
    old = json.loads(statefile.read_text(encoding="utf-8")) if statefile.is_file() else {}
    c.require(not old or old["project"]==root.name, "Use one baseline directory per Project")
    c.require(old.get("checkout", str(root)) == str(root), "Use one baseline directory per checkout")
    de = c.SETTINGS["documentation"].get("language", "en") == "de"
    discovered,leads,warnings = discover(root,index,git,de)
    import layout
    for module, entry in layout.entries():
        kind = str(module) if module else ("Thema" if de else "Topic")
        status = "✓" if entry.is_file() else ("fehlt" if de else "missing")
        warnings.append(f"- {kind} → `{entry.relative_to(root).as_posix()}` ({status})")
        if module and (root / module / "docs").is_dir():
            warnings.append(f"- {'Migration prüfen' if de else 'Review migration'} · `{module}/docs/`")
    rows = discovered
    if args.plan:
        plan = c.tomllib.loads(args.plan.read_text(encoding="utf-8"))
        c.require(set(plan)=={"capabilities"} and plan["capabilities"], "Expected [[capabilities]] in plan")
        rows = plan["capabilities"]
    elif old.get("planned"):
        raise ValueError("Resume with the reviewed --plan file")
    else:
        warnings.append("Vorläufige Einteilung. Hinweise prüfen und suggested.toml als Arbeitsplan kopieren." if de else
                        "Provisional grouping. Review source leads and copy suggested.toml to an editable plan.")
    if not index.exists():
        warnings.append("Der Dokumentationsindex fehlt. Vor der Prüfung anlegen." if de else
                        "The Project index is missing. Create it before verification.")
    cards = prepare(rows,root,out)
    history = old.get("history",{})
    removed = sorted((set(old.get("capabilities",{})) | set(old.get("removed",[]))) - cards.keys())
    if removed:
        warnings.append("Aus dem Plan entfernt · " + ", ".join(removed) + ". Bewertungen bleiben erhalten." if de else
                        "Removed from plan · " + ", ".join(removed) + ". Prior reviews retained.")
    queue,_,_ = progress(cards,history)
    if args.record:
        c.require(mode!="A" and args.plan, "Recording needs a reviewed plan in mode B or C")
        data = c.tomllib.loads(args.record.read_text(encoding="utf-8"))
        c.require(set(data)=={"reviews"} and data["reviews"], "Expected [[reviews]] entries")
        reviews = data["reviews"]
        if args.limit:
            c.require(len(reviews) <= args.limit and all(row["id"] in queue[:args.limit] for row in reviews),
                      "Record only the active capabilities in the limited batch")
        if mode=="B":
            c.require(len(reviews)==1 and queue and reviews[0]["id"]==queue[0],
                      "Review only the next guided capability")
        # Use the plan's own questions before merging earlier review questions.
        cards = prepare(rows,root,out)
        seen = set()
        for review in reviews:
            key = review["id"]
            c.require(key in cards and key not in seen, f"Unknown or duplicate assessment {key}")
            seen.add(key)
            entries = history.setdefault(key,[])
            item = apply_review(review,cards[key],mode,entries)
            if not entries or entries[-1] != item:
                entries.append(item)
    queue,questions,template = progress(cards,history)
    snap = snapshot(root) if git else {}
    state = dict(project=root.name,checkout=str(root),mode=mode,mode_source="command" if args.mode else pref["source"],
                 revision=snap.get("head","unversioned"),local_paths=len(snap.get("local",{})),
                 fingerprint=snap.get("fingerprint"),planned=bool(args.plan),leads=leads,history=history,
                 capabilities=cards,removed=removed,questions=questions,warnings=warnings,
                 active=[] if mode=="A" else queue[:1] if mode=="B" else queue[:args.limit])
    import product
    inventory,work = render(state,out,root,de)
    gaps = product.gap_register()
    if gaps:
        state["remaining_checks"] = gaps
        inventory += "\n" + product.gap_summary(gaps, de) + "\n"
    c.write(out, {"inventory.md":inventory,"work.md":work,"baseline.json":c.json_text(state),
                  "suggested.toml":toml_rows("capabilities",discovered,de),"review-template.toml":toml_rows("reviews",template,de)})
    if de:
        print(f"Modus {mode} · Funktionen {len(cards)} · aktiv {len(state['active'])} · Fragen {len(questions)}")
        return
    noun = "capability" if len(cards)==1 else "capabilities"
    print(f"Mode {mode} · {len(cards)} {noun} · {len(state['active'])} active · {len(questions)} questions")
