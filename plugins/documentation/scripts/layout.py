"""Discover source modules and check navigation without guessing audience membership."""
import re
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

import common as c


def modules(selection):
    if selection == "maven":
        pom = c.ROOT / "pom.xml"
        c.require(pom.is_file() and not pom.is_symlink(), "Expected a local pom.xml")
        try:
            project = ElementTree.parse(pom)
        except ElementTree.ParseError as error:
            raise ValueError(f"Check pom.xml: {error}") from error
        selection = [(n.text or "").strip() for n in project.findall("./{*}modules/{*}module")]
    c.require(isinstance(selection, list) and selection, "Select a nonempty module list or maven")
    result = {}
    for value in selection:
        c.require(isinstance(value, str) and re.fullmatch(r"[\w.-]+(?:/[\w.-]+)*", value)
                  and all(part not in (".", "..") for part in value.split("/")),
                  f"Use a relative module directory for {value}")
        path = c.ROOT / value
        c.require(path.resolve() == path and path.name not in result,
                  f"Linked or duplicate module {value}")
        result[path.name] = path
    return result


def entries():
    """Report leads even before a legacy project has opted into strict checks."""
    docs = c.SETTINGS["documentation"]
    root = c.INDEX.parent
    if docs.get("continuous") and "modules" not in docs:
        return
    selected = docs.get("modules")
    if selected is None and (c.ROOT / "pom.xml").is_file():
        try:
            selected = list(modules("maven").values())
        except ValueError:
            selected = []
    else:
        selected = list(modules(selected).values()) if selected is not None else []
    for path in selected:
        yield path.relative_to(c.ROOT), root / "modules" / path.name / "README.md"
    for path in sorted((root / "topics").glob("*/README.md")):
        yield None, path


def links(path):
    for node in c.nodes(c.document(path)["blocks"]):
        if node.get("t") == "Link":
            url = urlsplit(node["c"][-1][0])
            if not (url.scheme or url.netloc or url.query) and url.path:
                yield (path.parent / unquote(url.path)).resolve()


def check():
    docs = c.SETTINGS["documentation"]
    if "modules" not in docs and not docs.get("topics") and not docs.get("continuous"):
        return
    root = c.INDEX.parent
    pages = set(c.sources())
    pages.discard(c.ROOT / "README.md")
    seen, pending = set(), {c.INDEX}
    while pending:
        path = pending.pop()
        seen.add(path)
        pending.update((set(links(path)) & pages) - seen)
    if docs.get("continuous"):
        c.require(not any((root / "topics").rglob("*.md")), "Consolidate remaining application topics")
    for group in ("modules", "topics"):
        if group not in docs or docs[group] is False:
            continue
        folder = root / group
        names = {path.relative_to(folder).parts[0] for path in pages if path.is_relative_to(folder)}
        c.require(names, f"Missing chapters in {folder}")
        if group == "modules":
            sources = modules(docs[group])
            c.require(names == sources.keys(), f"Check module chapters {sorted(names ^ sources.keys())}")
        for name in sorted(names):
            entry = folder / name / "README.md"
            c.require(entry in pages, f"Missing chapter {entry}")
            if group == "modules":
                intro = sources[name] / "README.md"
                c.require(intro.is_file() and not intro.is_symlink() and entry in links(intro),
                          f"Link {intro} to {entry}")
                for node in c.nodes(c.document(intro)["blocks"]):
                    if node.get("t") in ("Link", "Image"):
                        c.check_link(intro, node["c"][-1][0])
    c.require(pages == seen, f"Unreachable from {c.INDEX}: {sorted(str(p) for p in pages - seen)}")


def check_selection(role, audience, kinds, catalog, selected):
    """Require a decision for each primary marked section in an enabled tree."""
    root = c.INDEX.parent
    folders = [root / group for group in ("modules", "topics") if c.SETTINGS["documentation"].get(group)]
    missing = [f"{path.relative_to(c.ROOT)}#{anchor}"
               for (path, anchor), (kind, readers, _) in catalog.items()
               if kind in kinds and audience in readers and (path, anchor) not in selected
               and any(path.is_relative_to(folder) for folder in folders)]
    c.require(not missing, f"Unassigned {role} sections {missing}")
