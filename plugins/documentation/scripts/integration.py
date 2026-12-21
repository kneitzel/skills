"""Reconcile per-ticket Git ranges with each checkout's integrated net change."""
import common as c
from pathlib import Path
import ticket


def revision(root, ref):
    c.require(isinstance(ref, str) and ref, "Expected a Git revision")
    return ticket.commit(root, ref)


def ancestor(root, first, last):
    c.require(c.subprocess.run(["git","-C",root,"merge-base","--is-ancestor",first,last]).returncode == 0,
              f"{first[:12]} is not an ancestor of {last[:12]} in {root}")


def paths(root, first, last):
    return {c.os.fsdecode(name) for name in ticket.git(root,"diff","--name-only","--no-renames","-z",
                                                        first,last,"--").split(b"\0") if name}


def file_link(value, out):
    path = Path(value).resolve(strict=True)
    c.require(path.is_file(), f"Missing file {value}")
    return c.local(path, out)


def main(argv):
    parser = c.argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--settings", type=Path, help="Presentation settings for this integration")
    args = parser.parse_args(argv)
    config = c.tomllib.loads(args.manifest.read_text(encoding="utf-8"))
    settings = c.json.loads(args.settings.read_bytes()) if args.settings else {}
    prefs = settings.get("review", {})
    de = settings.get("documentation", {}).get("language") == "de"
    profile = prefs.get("presentation.sections.repositories", {}).get("value", "C")
    c.require(profile in ("A","B","C"), "Unknown integration profile")
    c.require(set(config)=={"projects"} and config["projects"], "Expected [[projects]] entries")
    lines = ["# Integrated changes", f"Profile {profile} · [Inventory](changes.json) · Committed Git ranges only. Local edits and release decisions are separate."]
    if de:
        lines = ["# Integrierte Änderungen",
                 f"Profil {profile} · [Inventar](changes.json) · Nur eingecheckte Änderungen. Lokalen Stand und Freigabe getrennt prüfen."]
    headings = {"Net change": "Nettoänderungen", "Touched without net change": "Berührt, im Ergebnis unverändert",
                "Net paths outside ticket comparisons": "Änderungen ohne Ticketbezug",
                "Overlapping comparisons": "Überschneidungen"}
    projects, seen = [], set()
    for entry in config["projects"]:
        c.require(set(entry) == {"repo","base","result","tickets"} and entry["tickets"], "Check project fields")
        root = Path(entry["repo"]).resolve(strict=True)
        c.require(root not in seen and Path(ticket.git(root,"rev-parse","--show-toplevel").decode().strip()).resolve()==root,
                  f"Duplicate or nested checkout {root}")
        c.check_output(root, args.out)
        seen.add(root)
        start, end = [revision(root,entry[k]) for k in ("base","result")]
        ancestor(root,start,end)
        net = paths(root,start,end)
        touched, owners, reports, risks = set(), {}, {}, []
        label = "Workspace" if entry["repo"] == "." else entry["repo"]
        paths_label = "geänderte Pfade" if de else "net paths"
        lines.extend([f"## {label} · {len(net)} {paths_label}", f"`{start}` → `{end}`"])
        for item in entry["tickets"]:
            c.require(set(item)=={"id","ticket","report","base","result","risks"}, "Check ticket fields")
            key = item["id"]
            c.require(key and key not in reports and isinstance(item["risks"],list), f"Invalid ticket {key}")
            a,b = [revision(root,item[k]) for k in ("base","result")]
            ancestor(root,start,a)
            ancestor(root,a,b)
            ancestor(root,b,end)
            links = [file_link(item[k],args.out) for k in ("ticket","report")]
            lines.append(f"- [{key}]({links[0]}) · [Review]({links[1]}) · `{a[:12]} → {b[:12]}`")
            risks.extend(f"{key} · {risk}" for risk in item["risks"])
            reports[key] = dict(base=a,result=b,ticket=links[0],report=links[1])
            for name in paths(root,a,b):
                owners.setdefault(name,[]).append(key)
                touched.add(name)
        # Compare actual file identities at both endpoints, including paths reverted inside a ticket.
        for value in ticket.git(root,"log","--full-history","--format=","--name-only","--no-renames",
                                "-z",start+".."+end,"--").split(b"\0"):
            if value:
                touched.add(c.os.fsdecode(value))
        groups = {"Net change":sorted(net), "Touched without net change":sorted(touched-net),
                  "Net paths outside ticket comparisons":sorted(net-owners.keys()),
                  "Overlapping comparisons":sorted(name for name,ids in owners.items() if len(ids)>1)}
        lines.append("### Verbleibende Risiken" if de else "### Remaining risks")
        lines.extend(["- " + risk for risk in risks] or ["Keine angegeben. Reviews prüfen." if de else "None supplied. Check the original reviews."])
        for title, names in groups.items():
            lines.append(f"### {headings[title] if de else title} · {len(names)}")
            if not names or profile == "A" and title == "Net change":
                continue
            collapse = profile == "C" and title == "Net change"
            if collapse:
                lines.append("<details><summary>" + ("Pfade und Ticketvergleiche" if de else "All paths and ticket comparisons") + "</summary>")
            for name in names:
                refs = [f"[{key}]({reports[key]['report']})" for key in owners.get(name,[])]
                lines.append(f"- `{name}` · " + (", ".join(refs) or ("Verlauf prüfen" if de else "inspect history")))
            if collapse:
                lines.append("</details>")
        projects.append(dict(repo=entry["repo"], base=start,result=end, tickets=reports, groups=groups,
                             comparisons=owners, risks=risks))
    c.write(args.out, {"changes.md":"\n\n".join(lines)+"\n","changes.json":c.json_text(projects)})
