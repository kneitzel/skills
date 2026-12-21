"""Find candidate chapters to edit. Use --rule for direct scope and --changed for changed paths."""
import common as c
from urllib.parse import urlsplit, unquote


def main(argv):
    parser = c.inputs(__doc__)
    parser.add_argument("--rule", action="append", default=[])
    parser.add_argument("--changed", action="append", default=[], help="Project-relative file")
    args = parser.parse_args(argv)
    prefs = c.load(args)
    mode = prefs["traceability.mode"]["value"]
    rules, checks = (c.rule_rows(k) for k in ("functional-specification", "verification-by-rule"))
    names, sections = c.catalog()
    selected = set(args.rule)
    unknown = selected - rules.keys()
    c.require(not unknown, f"Unknown rule IDs {sorted(unknown)}")
    changes = set()
    for name in args.changed:
        path = (c.ROOT / name).resolve()
        c.require(not c.Path(name).is_absolute() and path.is_relative_to(c.ROOT), f"Invalid change {name}")
        changes.add(path)
    reasons = {rule: ["direct"] for rule in selected}
    mapped = set()
    if mode != "explicit":
        for key, (path, cells) in checks.items():
            for n in c.nodes(cells):
                if n.get("t") != "Link":
                    continue
                link = urlsplit(n["c"][-1][0])
                for changed in changes:
                    target = unquote(link.path)
                    if ((link.netloc and target.endswith("/" + changed.relative_to(c.ROOT).as_posix()))
                            or (not link.netloc and (path.parent / target).resolve() == changed)):
                        reasons.setdefault(key, []).append("file " + changed.relative_to(c.ROOT).as_posix())
                        mapped.add(changed)
        for key, (path, _) in rules.items():
            if path in changes:
                reasons.setdefault(key, []).append("specification file")
                mapped.add(path)
    if mode != "inferred":
        for (path, anchor), (_, _, links) in sections.items():
            if path in changes:
                for rule in links:
                    reasons.setdefault(rule, []).append("relates " + anchor)
                    mapped.add(path)
    if not reasons and not args.changed:
        reasons = {rule: ["inventory"] for rule in rules}
    reasons = {key: sorted(set(labels)) for key, labels in reasons.items()}
    de = c.SETTINGS["documentation"].get("language") == "de"
    lines = (["# Dokumentation prüfen", f"Zuordnung · {mode} · Kandidaten einzeln prüfen"] if de else
             ["# Current documentation review", f"Traceability · {mode} · candidates require review"])
    rule_label, check_label = ("Regel", "Nachweis") if de else ("Rule", "Verification")
    affected = {}
    unmapped = sorted(path.relative_to(c.ROOT).as_posix() for path in changes - mapped)
    if unmapped:
        lines.append(("**Nicht zugeordnete Änderungen prüfen**\n\n" if de else "**Inspect unmapped changes**\n\n") + "\n".join(f"- `{name}`" for name in unmapped))
    for rule in sorted(reasons):
        path, cells = rules[rule]
        lines.extend([f"## {rule}", ", ".join(reasons[rule]),
                      f"[{rule_label}]({c.local(path,args.out,'functional-specification')}) · {c.plain(cells[2])}"])
        if rule in checks:
            source, row = checks[rule]
            lines.append(f"[{check_label}]({c.local(source,args.out,'verification-by-rule')})")
            blocks = c.deepcopy([b for cell in row[1:] for b in cell[-1]])
            for item in c.nodes(blocks):
                if item.get("t") == "Link":
                    link = item["c"][-1]
                    if not urlsplit(link[0]).scheme:
                        target, anchor = c.resolve(source, link[0])
                        link[0] = c.local(target, args.out, anchor)
            lines.append(c.render(blocks, "gfm"))
        else:
            lines.append("**Nachweiszeile fehlt**" if de else "**Missing verification row**")
        for name, key in sorted(names.items()):
            kind, audience, related = sections[key]
            if rule in related:
                affected.setdefault(rule, []).append(name)
                lines.append(f"- [ ] [{name}]({c.local(key[0],args.out,key[1])}) · {kind} · {', '.join(audience)}")
    c.write(args.out, {"impact.md": "\n\n".join(lines) + "\n",
                       "scope.json": c.json_text(dict(rules=reasons, unmapped=unmapped, sections=affected))})
    return 2 if unmapped else 0
