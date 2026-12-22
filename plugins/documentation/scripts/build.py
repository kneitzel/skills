"""Render local HTML editions from a matching verification record. Never publish."""
import common as c
import layout
import product
from settings import EDITIONS, HANDBOOKS
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

STYLE = """body{font:17px/1.58 system-ui;background:#faf9f5;color:#142637;margin:auto;max-width:76rem;padding:2rem}
main{max-width:65rem;margin:auto} h1,h2,h3{line-height:1.2;color:#123954}h2{border-top:1px solid #bdc9cb;padding-top:1.6rem}
a{color:#006966;text-underline-offset:.2em} table{width:100%;border-collapse:collapse;display:block;overflow:auto}
th,td{text-align:left;padding:.6rem;vertical-align:top;border-bottom:1px solid #cad6d8}
pre,code{overflow-wrap:anywhere;white-space:pre-wrap}aside,nav,details{background:#edf3f1;padding:1rem;margin:1rem 0}
summary{cursor:pointer}aside{background:#fff0d4}article{scroll-margin:1rem}li+li{margin-top:.4rem}
body{overflow-wrap:anywhere;padding:clamp(1rem,4vw,2.5rem)}
h1{font:normal clamp(2rem,4vw,3.3rem)/1.12 Georgia,serif}
.guide{max-width:49rem}.guide nav{border-left:4px solid #19726a}
.guide nav ol{margin:.5rem 0;padding-left:1.75rem}.guide nav li::marker{color:#486674}
.steps{display:flex;justify-content:space-between;gap:1em;flex-wrap:wrap}
.rule{padding:.3em 1em;margin:1.1em 0;background:white;border-left:4px solid #aac6c1}
.rule:target,article:target h2{border-color:#b47817;background:#fff0d4}
@media print{body{padding:0;background:white}.steps{display:none}.rule{break-inside:avoid}h2,h3{break-after:avoid}}"""


def project_language():
    return c.SETTINGS["documentation"].get("language", "en")


def page(title, body, lang):
    if lang != project_language():
        notice = ("Quellsprache der Kapitel: Englisch" if lang == "de"
                  else "Source language of chapters: German")
        body = f"<aside>{notice}</aside>" + body
    return (f'<!doctype html><html lang="{lang}"><meta charset="utf-8"><meta name="viewport" '
            'content="width=device-width, initial-scale=1"><title>' + escape(title) +
            '</title><style>' + STYLE + '</style><main><h1>' + escape(title) + '</h1>' +
            body + '</main></html>\n')


def render_doc(path, blocks, targets, out, allowed=None, edition="player"):
    for n in c.nodes(blocks):
        kind = n.get("t")
        if kind == "Header":
            n["c"][1][0] = targets[path,n["c"][1][0]]
        if kind in ("RawBlock", "RawInline"):
            if allowed is None and c.re.fullmatch(r"(?:</?details>|<summary>[^<>]+</summary>|\s)+", n["c"][1]):
                continue
            c.require(n["c"][1].strip().startswith("<!--") and n["c"][1].strip().endswith("-->"),
                      f"Review raw HTML in {path}")
            n["c"][1] = ""
        if kind in ("Image","Link"):
            link = n["c"][-1]
            if kind == "Image":
                c.require(allowed is None and not urlsplit(link[0]).scheme, "Review image separately")
            if urlsplit(link[0]).scheme:
                c.require(urlsplit(link[0]).scheme in ("https","mailto"), f"Check external link {link[0]}")
                continue
            key = c.resolve(path, link[0])
            if key in targets:
                link[0] = "#" + targets[key]
            else:
                c.require(allowed is None or key in allowed,
                          f"Unclassified {edition} link {link[0]} in {path}")
                link[0] = c.local(key[0], out, key[1])
    return c.render(blocks)


def internal(out, report):
    paths = [c.INDEX] + [path for path in c.sources() if path != c.INDEX]
    targets = {}
    for i, path in enumerate(paths):
        targets[path,""] = f"doc-{i}"
        for node in c.nodes(c.document(path)["blocks"]):
            if node.get("t") == "Header":
                anchor = node["c"][1][0]
                targets[path,anchor] = f"doc-{i}-{anchor}"
    lang = project_language()
    toc = STRINGS[lang][0]
    contents = [f'<nav id="contents"><strong>{toc}</strong><ol>']
    articles = []
    current = None
    for path in paths:
        rel = path.relative_to(c.ROOT)
        parts = rel.parts[len(c.INDEX.parent.relative_to(c.ROOT).parts):]
        group = "/".join(parts[:2]) if len(parts) >= 3 and parts[0] in ("modules", "topics") else None
        if group != current:
            if current:
                contents.append("</ol></li>")
            if group:
                contents.append(f"<li>{escape(group)}<ol>")
            current = group
        name = escape(rel.as_posix())
        ident = targets[path,""]
        contents.append(f'<li><a href="#{ident}">{name}</a></li>')
        blocks = c.deepcopy(c.document(path)["blocks"])
        html = render_doc(path, blocks, targets, out)
        articles.append(f'<article id="{ident}"><a href="#contents">{toc}</a>{html}</article>')
    if current:
        contents.append("</ol></li>")
    title = "Interne Vorschau" if lang == "de" else "Internal preview"
    return page(c.ROOT.name + " · " + title, warnings(report, lang) + "".join(contents) +
                "</ol></nav>" + "".join(articles), lang)


def warnings(report, lang):
    items = report["blockers"]
    heading = "Prüfung offen" if lang == "de" else "Review open"
    return f"<aside>{heading}<ul>" + "".join(f"<li>{escape(v)}</li>" for v in items) + "</ul></aside>" if items else ""


def player(out):
    lang = project_language()
    toc, previous, following, _, _ = STRINGS[lang]
    source = c.resolve(c.ROOT / "README.md", c.SETTINGS["documentation"]["player_edition"])[0]
    contents, queue, _, selected, links = c.selection(c.tomllib.loads(source.read_text(encoding="utf-8")))
    for asset in c.SETTINGS["documentation"].get("player_assets", []):
        key = c.resolve(c.ROOT / "README.md", asset)
        c.require(key[0].suffix != ".md", "Use link_only for Markdown sections")
        links.add(key)
    targets = {key:f"chapter-{i}" for i, (*_, key) in enumerate(queue)}
    targets[contents] = "contents"
    nav, articles = [], []
    for i,(group, label, title, key) in enumerate(queue):
        path, anchor = key
        _, blocks = c.section(path, anchor)
        blocks.pop(0)
        if blocks and c.comment(blocks[0],"relates"):
            blocks.pop(0)
        # Replace source navigation with edition navigation. Preserve in-edition references.
        if blocks and blocks[-1]["t"] == "Para":
            footer = blocks[-1]["c"]
            if (footer and footer[0]["t"] == "Link" and c.plain(footer[0]["c"][1]) == "Player guide contents"
                    and all(n["t"] in ("Link","Space","SoftBreak") or n.get("c") == "·" for n in footer)):
                blocks.pop()
                for n in footer:
                    if n["t"] == "Link" and c.resolve(path, n["c"][-1][0]) in selected:
                        blocks.append({"t":"Para","c":[n]})
        c.require(blocks, f"Empty task {title}")
        html = render_doc(path, blocks, targets, out, links)
        heading = escape(f"{label} · {title}")
        nav.append(f'<li><a href="#chapter-{i}">{heading}</a></li>')
        steps = [f'<a href="#contents">{toc}</a>']
        if i:
            steps.insert(0,f'<a href="#chapter-{i-1}">{previous}</a>')
        if i+1 < len(queue):
            steps.append(f'<a href="#chapter-{i+1}">{following}</a>')
        articles.append(f'<article id="chapter-{i}"><h2>{heading}</h2>{html}<nav>{" · ".join(steps)}</nav></article>')
    title = "Spielerhandbuch · Vorschau" if lang == "de" else "Player guide preview"
    return page(c.ROOT.name + " · " + title, f'<nav id="contents"><strong>{toc}</strong><ol>' +
                "".join(nav) + "</ol></nav>" + "".join(articles), lang)


# A consuming developer needs integration tasks. A maintainer needs implementation details.
ROLES = {
    "user": ("user", {"task"}),
    "integration": ("developer", {"task"}),
    "operator": ("operator", {"procedure", "troubleshooting"}),
    "developer": ("developer", {"implementation"}),
}
STRINGS = {
    "en": ("Contents", "Previous", "Next", "Appendix", "Expected result"),
    "de": ("Inhalt", "Zurück", "Weiter", "Anhang", "Erwartetes Ergebnis"),
}


def items(config, key):
    values = config.get(key, [])
    c.require(isinstance(values, list) and all(isinstance(v, str) and v.strip() for v in values)
              and len(values) == len(set(values)), f"Invalid or duplicate entries in {key}")
    return values


def heading(path):
    title = next((c.plain(b["c"][2]) for b in c.document(path)["blocks"]
                  if b["t"] == "Header" and b["c"][0] == 1), "")
    c.require(title, f"Add a chapter heading in {path}")
    return title


def selected_sections(role, config, ids, catalog, appendix_label):
    audience, primary = ROLES[role]
    main = items(config, "sections")
    c.require(main, f"Empty {role} handbook")
    names = main + items(config, "appendix")
    classified = {*names, *items(config, "link_only")}
    layout.check_selection(role, audience, primary, catalog, {ids[n] for n in classified if n in ids})
    for i, name in enumerate(names):
        c.require(name in ids, f"Unknown {role} section {name}")
        path, anchor = key = ids[name]
        kind, readers, _ = catalog[key]
        appendix = i >= len(main)
        allowed = {"reference", "example", "troubleshooting"} if appendix else primary
        c.require(audience in readers and kind in allowed, f"Wrong audience or section kind for {role} at {name}")
        title, blocks = c.section(path, anchor)
        blocks.pop(0)
        if blocks and c.comment(blocks[0], "relates"):
            blocks.pop(0)
        c.require(blocks and c.plain(blocks).strip(), f"Empty section {name}")
        label = heading(path)
        if path == c.ROOT / "README.md":
            label = title
        elif any(other != name and other in ids and ids[other][0] == path for other in names):
            label += " · " + title
        if appendix:
            label = appendix_label + " · " + label
        yield key, name, label, blocks


def specifications(config, result_label):
    by_path = {}
    for rule, (path, cells) in c.rule_rows("functional-specification").items():
        c.require(len(cells) == 3, f"Expected ID, action and expected result for {rule}")
        by_path.setdefault(path, []).append((rule, cells))
    paths = [c.resolve(c.ROOT / "README.md", value) for value in items(config, "chapters")]
    c.require(paths and all(not anchor for _, anchor in paths) and len(paths) == len(by_path)
              and {p for p, _ in paths} == by_path.keys(), "List every specification chapter exactly once")
    for path, _ in paths:
        blocks = []
        for rule, cells in by_path[path]:
            action, result = (c.deepcopy(cell[-1]) for cell in cells[1:])
            c.require(c.plain(action).strip() and c.plain(result).strip(), f"Empty specification for {rule}")
            parts = [{"t":"Para", "c":[{"t":"Strong", "c":[{"t":"Str", "c":rule}]}]}]
            for group in (action, result):
                for block in group:
                    if block["t"] == "Plain":
                        block["t"] = "Para"
                parts.extend(group)
                if group is action:
                    parts.append({"t":"Para", "c":[{"t":"Emph", "c":[{"t":"Str", "c":result_label}]}]})
            blocks.append({"t":"Div", "c":[[rule, ["rule"], []], parts]})
        yield (path, "functional-specification"), "rules-" + by_path[path][0][0], heading(path), blocks


def handbook(role, config, out, report):
    spec = role == "specification"
    if not spec and "contents" in config:
        config = product.reading_order(config, c.catalog()[0])
    fields = {"title", "lang", "references", "link_only"} | ({"chapters"} if spec else {"sections", "appendix"})
    c.require(isinstance(config, dict) and config.keys() <= fields, f"Review unknown fields in {role}")
    title, lang = config.get("title"), config.get("lang", project_language())
    c.require(isinstance(title, str) and title.strip() and lang in STRINGS, f"Check title and lang for {role}")
    contents, prev, following, appendix, expected = STRINGS[lang]
    ids, catalog = c.catalog()
    if spec and "specification" in c.SETTINGS["documentation"]:
        path = product.source("specification")
        blocks = c.deepcopy(c.document(path)["blocks"])
        targets = {(path, b["c"][1][0]): b["c"][1][0] for b in blocks if b["t"] == "Header"}
        for block in blocks:
            if block["t"] == "Table":
                for _, _, _, body in block["c"][4]:
                    for attrs, cells in body:
                        key = c.plain(cells[0])
                        if c.RULE.fullmatch(key):
                            attrs[0] = key
        return page(title, warnings(report, lang) + render_doc(path, blocks, targets, out), lang)
    queue = list(specifications(config, expected) if spec else selected_sections(role, config, ids, catalog, appendix))
    targets = {key: "section-" + name for key, name, _, _ in queue}
    c.require(len(queue) == len(targets), f"Repeated {role} selection")
    allowed = set()
    for name in items(config, "link_only"):
        c.require(name in ids and ids[name] not in targets, f"Unknown or conflicting link_only target {name}")
        allowed.add(ids[name])
    for url in items(config, "references"):
        origin = c.ROOT / "README.md"
        c.require(not Path(c.unquote(url)).is_absolute(), f"Use a project-relative reference for {url}")
        key = c.resolve(origin, url)
        c.check_link(origin, url)
        c.require(key not in catalog and key not in targets, f"Use a section ID for {url}")
        allowed.add(key)
    nav, articles = [], []
    for i, (key, _, label, blocks) in enumerate(queue):
        ident = targets[key]
        text = escape(label)
        nav.append(f'<li><a href="#{ident}">{text}</a></li>')
        steps = [f'<a href="#contents">{contents}</a>']
        if i:
            steps.insert(0, f'<a href="#{targets[queue[i-1][0]]}">← {prev}</a>')
        if i+1 < len(queue):
            steps.append(f'<a href="#{targets[queue[i+1][0]]}">{following} →</a>')
        html = render_doc(key[0], blocks, targets, out, allowed, role)
        articles.append(f'<article id="{ident}"><h2>{text}</h2>{html}<nav class="steps">{"".join(steps)}</nav></article>')
    notice = warnings(report, lang) if spec else ""
    return page(c.ROOT.name + " · " + title, '<div class="guide">' + notice +
                f'<nav id="contents"><strong>{contents}</strong><ol>' + "".join(nav) +
                "</ol></nav>" + "".join(articles) + "</div>", lang)


def coverage(out, report):
    lang = project_language()
    title, verification, evidence = (("Funktionale Abdeckung", "Prüfung", "Nachweis") if lang == "de"
                                     else ("Functional coverage", "Verification", "Evidence"))
    body = [warnings(report, lang), " · ".join(f"{escape(s)} {n}" for s,n in sorted(report["counts"].items()))]
    profile = c.SETTINGS["review"]["presentation.sections.coverage"]["value"]
    checks = c.rule_rows("verification-by-rule")
    for key, entry in sorted(report["outcomes"].items()):
        label = escape(f"{key} · {entry['status']} · {entry['summary']}")
        rule = key.partition("/")[0]
        path = checks[rule][0]
        label += f' · <a href="{escape(c.local(path,out,"verification-by-rule"))}">{verification}</a>'
        if ticket := report.get("tickets", {}).get(key):
            file = Path(ticket)
            c.require(ticket in report["inputs"], "Reverify the linked ticket")
            label += f' · <a href="{escape(c.local(file,out))}">Ticket {escape(file.name.split("-")[0])}</a>'
        if entry.get("evidence"):
            u = urlsplit(entry["evidence"])
            if u.scheme == "https":
                link = entry["evidence"]
            else:
                value = entry["evidence"].partition("#")[0]
                path = Path(c.unquote(value)).resolve()
                c.require(str(path) in report["inputs"], "Reverify local evidence from the original directory")
                link = c.local(path, out, c.unquote(u.fragment))
            label += f' · <a href="{escape(link)}">{evidence}</a>'
        if gap := report.get("remaining_checks", {}).get(key):
            label += " · " + " · ".join(escape(gap[field]) for field in
                                        ("kind", "functional", "environment", "automation", "release"))
        proposal = escape(report["findings"].get(key,{}).get("proposal",""))
        if profile == "C" and proposal:
            body.append(f"<details><summary>{label}</summary>{proposal}</details>")
        else:
            body.append(f"<p>{label}</p>" + (f"<p>{proposal}</p>" if profile == "B" and proposal else ""))
    return page(c.ROOT.name + " · " + title, "".join(body), lang)


class Navigation(HTMLParser):
    """Validate all fragment links in memory before replacing any previous book."""
    def __init__(self, html, edition):
        super().__init__()
        self.ids, self.links = set(), set()
        self.feed(html)
        self.close()
        c.require(self.links <= self.ids, f"Missing {edition} destinations {sorted(self.links-self.ids)}")

    def handle_starttag(self, tag, attrs):
        node = dict(attrs)
        if "id" in node:
            c.require(node["id"] not in self.ids, f"Duplicate HTML ID {node['id']}")
            self.ids.add(node["id"])
        if node.get("href", "").startswith("#"):
            self.links.add(c.unquote(node["href"][1:]))


def main(argv):
    parser = c.inputs(__doc__)
    parser.add_argument("--verification", type=Path, required=True)
    parser.add_argument("--edition", action="append", choices=EDITIONS)
    args = parser.parse_args(argv)
    c.load(args)
    report = c.json.loads(args.verification.read_text(encoding="utf-8"))
    c.require(c.input_hashes(map(Path, report["inputs"])) == report["inputs"], "Reverify changed inputs")
    c.require(report["fingerprint"] == c.fingerprint(), "Refresh verification for these sources and preferences")
    c.check_sources()
    enabled = c.SETTINGS["build"]["editions"]
    books = {}
    if set(enabled).intersection(HANDBOOKS):
        source, _ = c.resolve(c.ROOT / "README.md", c.SETTINGS["documentation"]["handbooks"])
        books = c.tomllib.loads(source.read_text(encoding="utf-8"))
        c.require(books.keys() == set(enabled).intersection(HANDBOOKS), "Match handbooks with enabled editions")
    outputs = {}
    for name in args.edition or enabled:
        c.require(name in enabled, f"Edition {name} not enabled")
        if name in books:
            html = handbook(name, books[name], args.out, report)
        elif name == "internal":
            html = internal(args.out, report)
        elif name == "player":
            html = player(args.out)
        else:
            html = coverage(args.out, report)
        Navigation(html, name)
        outputs[name+".html"] = html
    c.write(args.out, outputs, extend=True)
