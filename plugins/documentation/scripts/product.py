"""Read the current specification, assessment tables and handbook links from Markdown."""
from functools import cache

import common as c


def source(field):
    path, anchor = c.resolve(c.ROOT / "README.md", c.SETTINGS["documentation"][field])
    c.require(not anchor and path.is_relative_to(c.INDEX.parent) and path.suffix == ".md",
              f"Keep {field} inside the documentation tree")
    return path


def tables(path):
    section = group = None
    described = False
    for block in c.document(path)["blocks"]:
        if block["t"] == "Header":
            level, attr, _ = block["c"]
            if level <= 3:
                described = False
            if level <= 2:
                section, group = attr[0], None
            elif level == 3:
                group = attr[0]
        elif block["t"] == "Para" and group:
            # A caption, code sample or link alone does not introduce a capability.
            described |= any(n["t"] == "Str" and any(ch.isalpha() for ch in n["c"])
                             for n in block["c"])
        elif block["t"] == "Table":
            if section == "functional-specification" and group:
                c.require(described, f"Add a functional description before the rules for {group} in {path}")
            if section == "remaining-checks" and "gap_register" in c.SETTINGS["documentation"]:
                header = block["c"][3][1]
                expected = ["outcome", *GAP_FIELDS]
                c.require(len(header) == 1 and
                          [c.plain(cell).strip().lower() for cell in header[0][1]] == expected,
                          f"Check column order in remaining checks in {path}")
            for _, _, _, body in block["c"][4]:
                for _, cells in body:
                    yield section, group, cells


@cache
def contract():
    spec = source("specification")
    c.require(spec != source("assessments"), "Separate the specification and assessment files")
    rules, groups = {}, {}
    decisions = {}
    architecture = False
    for section, group, cells in tables(spec):
        key = c.plain(cells[0]).strip()
        if section == "architecture-decisions":
            c.require(len(cells) >= 3 and all(c.plain(cell).strip() for cell in cells),
                      f"Explain the architecture decision {key} and its consequences")
            architecture = True
        elif section == "open-decisions":
            c.require(key and key not in decisions and len(cells) >= 2 and c.plain(cells[1]).strip(),
                      f"Check open decision {key}")
            decisions[key] = {"status": "open"}
        elif section == "functional-specification":
            c.require(group and c.RULE.fullmatch(key) and key not in rules and len(cells) == 3
                      and all(c.plain(cell).strip() for cell in cells), f"Invalid or duplicate rule {key} in {spec}")
            rules[key] = spec, cells
            groups[key] = group
    c.require(architecture and rules, f"Add architecture decisions and functional rules to {spec}")
    return rules, groups, decisions


def rule_anchor(key):
    return contract()[1][key] if "specification" in c.SETTINGS["documentation"] else "functional-specification"


def assessment():
    """Each outcome owns one local evidence target. No tracker or working-directory dependency."""
    path = source("assessments")
    _, groups, decisions = contract()
    outcomes = []
    for section, group, cells in tables(path):
        if section != "assessments":
            continue
        c.require(len(cells) == 5, f"Expected five assessment columns in {path}")
        key, status, summary, _, gap = [c.plain(cell).strip() for cell in cells]
        c.require(group and groups.get(key.partition("/")[0]) == group,
                  f"Check outcome {key} against the specification section {group}")
        item = dict(id=key, status=status, summary=summary)
        links = [node["c"][-1][0] for node in c.nodes(cells[3]) if node.get("t") == "Link"]
        c.require(len(links) <= 1, f"Choose one primary evidence link for {key}")
        if links:
            target, anchor = c.resolve(path, links[0])
            c.require(target != path, f"Use independent evidence for {key}")
            item["evidence"] = target.as_posix() + ("#" + anchor if anchor else "")
        if gap.startswith("Critical · "):
            item["critical"] = True
            gap = gap.removeprefix("Critical · ").strip()
        if status != "Complete":
            c.require(gap and gap not in ("-", "—"), f"Describe the remaining check for {key}")
            item["proposal"] = gap
        outcomes.append(item)
    c.require(outcomes, f"Missing assessments in {path}")
    return dict(outcomes=outcomes, decisions=decisions)


def reading_order(config, ids):
    """Use ordered Markdown links as the source for optional role previews."""
    if "contents" not in config:
        return config
    c.require(not {"sections", "appendix"}.intersection(config), "Keep role order only in Markdown")
    path, anchor = c.resolve(c.ROOT / "README.md", config["contents"])
    c.require(not anchor and path in c.sources(), f"Use a handbook page in the documentation tree: {path}")
    names = {key: name for name, key in ids.items()}
    result = {k: v for k, v in config.items() if k != "contents"}
    current = None
    for block in c.document(path)["blocks"]:
        if block["t"] == "Header":
            current = {"chapters": "sections", "contents": "sections", "inhalt": "sections", "appendix": "appendix", "anhang": "appendix"}.get(block["c"][1][0])
        elif current:
            c.require(block["t"] == "OrderedList", f"Use an ordered list under {current} in {path}")
            for item in block["c"][1]:
                links = [n["c"][-1][0] for n in c.nodes(item) if n.get("t") == "Link"]
                c.require(len(links) == 1, f"Use one chapter link per item in {path}")
                key = c.resolve(path, links[0])
                c.require(key in names, f"Link to a marked section in {path}: {links[0]}")
                result.setdefault(current, []).append(names[key])
    return result


def check_book(path, selected, audience, primary):
    """The index and the actual reader-facing text must agree on every primary section."""
    if not c.SETTINGS["documentation"].get("continuous"):
        return
    c.require(path in c.sources() and path.parent == c.INDEX.parent and path != c.INDEX,
              f"Keep the manual next to the index: {path}")
    _, catalog = c.catalog()
    expected = [key for key, (kind, readers, _) in catalog.items()
                if kind in primary and audience in readers]
    c.require(selected and all(key[0] == path for key in selected),
              f"Keep the primary {audience} chapters in {path}")
    c.require(selected == expected, f"Match the {audience} contents to the chapter order in {path}")


def check_navigation():
    import build
    from settings import HANDBOOKS
    docs = c.SETTINGS["documentation"]
    editions = set(c.SETTINGS["build"]["editions"])
    manuals = set()
    if "player" in editions:
        contents, queue, count, _, _ = c.selection(c.tomllib.loads(source_config("player_edition").read_text(encoding="utf-8")))
        check_book(contents[0], [item[-1] for item in queue[:count]], "player", {"task"})
        manuals.add(contents[0])
    roles = editions.intersection(HANDBOOKS)
    if roles:
        books = c.tomllib.loads(source_config("handbooks").read_text(encoding="utf-8"))
        c.require(books.keys() == roles, "Match handbooks with enabled editions")
        ids, catalog = c.catalog()
        for role, config in books.items():
            if role == "specification":
                c.require(config.get("chapters") == [docs["specification"]], "Use the product specification")
                continue
            c.require("contents" in config, f"Provide Markdown contents for {role}")
            order = reading_order(config, ids)
            keys = [key for key, *_ in build.selected_sections(role, order, ids, catalog, "Appendix")]
            c.require(len(keys) == len(set(keys)), f"Repeated {role} selection")
            if docs.get("continuous"):
                path = c.resolve(c.ROOT / "README.md", config["contents"])[0]
                c.require(path not in manuals, f"Use a distinct manual for {role}")
                manuals.add(path)
                check_book(path, keys[:len(order["sections"])], *build.ROLES[role])


def source_config(field):
    return c.resolve(c.ROOT / "README.md", c.SETTINGS["documentation"][field])[0]


GAP_KINDS = {"AUTOMATED_TEST", "PLATFORM_TEST", "DEVICE_TEST", "MANUAL_ACCEPTANCE", "EXTERNAL_INTEGRATION"}
GAP_FIELDS = ("kind", "functional", "environment", "evidence", "steps", "acceptance", "automation", "release")


def gap_register(results=None):
    """Read project Markdown and reconcile it with incomplete outcomes at verification."""
    if "gap_register" not in c.SETTINGS["documentation"]:
        return {}
    path = source("gap_register")
    c.require(path in c.sources(), "Keep the gap register in the project documentation")
    c.section(path, "remaining-checks")
    gaps = {}
    for section, _, cells in tables(path):
        if section != "remaining-checks":
            continue
        key, *values = [c.plain(cell).strip() for cell in cells]
        c.require(len(values) == len(GAP_FIELDS) and all(v and v not in {"-", "—"} for v in values),
                  f"Fill all nine verification fields for {key}")
        c.require(key and key not in gaps, f"Duplicate or empty check {key}")
        gap = dict(zip(GAP_FIELDS, values))
        for field, allowed in (("kind", GAP_KINDS),
                               ("functional", {"Complete", "Partial", "Missing", "Unassessed"}),
                               ("automation", {"automated", "assisted", "manual"}),
                               ("release", {"blocking", "review", "advisory"})):
            c.require(gap[field] in allowed, f"Invalid {field} for {key}")
        gaps[key] = gap
    if results is not None:
        pending = {key for key, item in results.items() if item["status"] != "Complete"}
        c.require(gaps.keys() == pending, f"Reconcile remaining checks {sorted(gaps.keys() ^ pending)}")
        for key, gap in gaps.items():
            c.require(gap["functional"] != "Complete" or results[key]["status"] == "Partial",
                      f"Functional evidence requires at least a partial result for {key}")
    return gaps


def gap_summary(gaps, de):
    """List pending environments without conflating automation and execution."""
    if not gaps:
        return ""
    title = "Offene Prüfungen" if de else "Remaining checks"
    return "## " + title + "\n\n" + "\n".join(
        f"- {key} · {row['kind']} · {row['environment']} · {row['automation']} · {row['release']}"
        for key, row in sorted(gaps.items()))
