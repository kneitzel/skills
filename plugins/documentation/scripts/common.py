"""Read a configured product index using the Pandoc GFM syntax tree."""
import argparse
from copy import deepcopy
from functools import cache
import json
from pathlib import Path
import re
import os
from hashlib import sha256
import subprocess
import shutil
import tomllib
from urllib.parse import urlsplit, unquote, quote

MARKER = re.compile(
    r"<!-- doc: id=([a-z][a-z0-9.-]*) kind=([a-z-]+) audience=([a-z]+(?:,[a-z]+)*) -->"
)
RULE = re.compile(r"[A-Z][A-Z0-9]*-[0-9]+")


def require(condition, message):
    if not condition:
        raise ValueError(message)


@cache
def pandoc():
    executable = shutil.which("pandoc")
    require(executable, "Install pandoc 3 and ensure it is on PATH for Markdown and HTML commands")
    return executable


@cache
def document(path):
    return json.loads(subprocess.check_output(
        [pandoc(), "-f", "gfm", "-t", "json", path]))


def nodes(value):
    if isinstance(value, dict):
        yield value
        yield from nodes(value.get("c"))
    if isinstance(value, list):
        for child in value:
            yield from nodes(child)


def plain(value):
    return "".join(n["c"] if n["t"] == "Str" else n["c"][1] if n["t"] == "Code" else " "
                   for n in nodes(value) if n.get("t") in ("Str", "Code", "Space", "SoftBreak"))


def section(path, anchor):
    """Stop at the very next heading, including subordinate technical material."""
    blocks = document(path)["blocks"]
    headers = [(i, b["c"][1][0], plain(b["c"][2])) for i, b in enumerate(blocks)
               if b["t"] == "Header"]
    for i, (start, name, title) in enumerate(headers):
        if name == anchor:
            end = headers[i + 1][0] if i + 1 < len(headers) else len(blocks)
            return title, deepcopy(blocks[start + 1:end])
    raise ValueError(f"No section {path}#{anchor}")


def resolve(origin, url):
    u = urlsplit(url)
    require(not (u.scheme or u.netloc or u.query), f"Unsupported relative link {url}")
    path = (origin.parent / unquote(u.path)).resolve() if u.path else origin
    require(path.is_relative_to(ROOT) and path.is_file(), f"Missing or non-project file {path}")
    return path, unquote(u.fragment)


def rule_rows(anchor):
    """Read the leading ID from the first cell of each rule table."""
    central = anchor == "functional-specification" and "specification" in SETTINGS["documentation"]
    if central:
        import product
        rows = product.contract()[0].copy()
    else:
        rows = {}
    for path in sources():
        if central and path == product.source("specification"):
            continue
        active = False
        for block in document(path)["blocks"]:
            if block["t"] == "Header":
                if (active and anchor == "verification-by-rule" and block["c"][0] > 2
                        and SETTINGS["documentation"].get("continuous")):
                    continue
                active = block["c"][1][0] == anchor
            elif active and block["t"] == "Table":
                if path == INDEX and plain(block["c"][3][1][0][1][0]) not in ("ID", "Rule"):
                    continue
                # Pandoc TableBody contains attributes, row head count, head and body.
                for _, _, _, body in block["c"][4]:
                    for _, cells in body:
                        key = plain(cells[0]).partition(" · ")[0]
                        require(not central, f"Move {key} from {path} to the product specification")
                        if anchor == "functional-specification":
                            require(RULE.fullmatch(key), f"Invalid rule ID {key} in {path}")
                        if RULE.fullmatch(key):
                            require(len(cells) >= 3, f"Insufficient columns for {key}")
                            require(key not in rows, f"Duplicate {key} in {anchor}")
                            rows[key] = path, cells
    return rows


def comment(block, name):
    return block["t"] == "RawBlock" and re.match(r"<!--\s*" + name + r"\s*:", block["c"][1])


def catalog():
    """Validate adjacent doc and optional relates comments, including omitted sections."""
    by_id, by_source = {}, {}
    rules = rule_rows("functional-specification")
    for path in sources():
        blocks = document(path)["blocks"]
        for i, block in enumerate(blocks):
            if comment(block, "relates"):
                require(i and comment(blocks[i - 1], "doc"), f"Misplaced relates in {path}")
            if not comment(block, "doc"):
                continue
            match = MARKER.fullmatch(block["c"][1].strip())
            require(match and i and blocks[i - 1]["t"] == "Header",
                    f"Malformed or misplaced section marker in {path}: {block['c'][1]}")
            name, kind, audience = match.groups()
            key = path, blocks[i - 1]["c"][1][0]
            require(name not in by_id, f"Duplicate section ID {name} in {path}")
            related = []
            if i + 1 < len(blocks) and comment(blocks[i + 1], "relates"):
                line = blocks[i + 1]["c"][1].strip()
                relation = re.fullmatch(r"<!-- relates: (.+) -->", line)
                require(relation, f"Malformed relates in {name}")
                related = relation[1].split()
                require(related and len(related) == len(set(related)), f"Invalid relates in {name}")
                for rule in related:
                    require(rule in rules, f"Unknown rule {rule} in {name}")
            by_id[name] = key
            by_source[key] = kind, audience.split(","), related
    return by_id, by_source


def outline(index, heading):
    _, blocks = section(index, heading)
    require(len(blocks) == 1 and blocks[0]["t"] == "OrderedList",
            "Expected one ordered list in the Player guide index")
    for item in blocks[0]["c"][1]:
        group = ""
        for n in nodes(item):
            if n.get("t") == "Strong":
                label = plain(n)
                group = group or label
            if n.get("t") == "Link":
                require(group, "Missing chapter name in Player guide")
                key = resolve(index, n["c"][-1][0])
                yield group, label, plain(n["c"][1]), key


def selection(config):
    if "specification" in SETTINGS["documentation"] and "appendix" not in config:
        import product
        order = product.reading_order({"contents": config["contents"].partition("#")[0]}, catalog()[0])
        config = {**config, "appendix": order.get("appendix", [])}
    require(set(config) == {"contents", "audience", "appendix", "link_only"},
            "Expected contents, audience, appendix and link_only")
    require(config["audience"] == "player", "This template is for the player edition")
    contents = resolve(ROOT / "README.md", config["contents"])
    by_id, by_source = catalog()
    queue = list(outline(*contents))
    task_count = len(queue)
    require(task_count, "Empty player guide")
    for field in ("appendix", "link_only"):
        ids = config[field]
        require(isinstance(ids, list) and len(ids) == len(set(ids)), f"Invalid {field}")
        for name in ids:
            require(name in by_id, f"Unknown {field} section {name}")
    for name in config["appendix"]:
        key = by_id[name]
        title, _ = section(*key)
        if title == "Troubleshooting":
            title = key[0].parent.name.capitalize() + " troubleshooting"
        queue.append(("Reference", "Reference", title, key))
    links = {by_id[name] for name in config["link_only"]}
    selected = set()
    for i, (_, _, _, key) in enumerate(queue):
        require(key in by_source, f"Missing section marker at {key}")
        require(key not in selected | links, f"Repeated or conflicting selection at {key}")
        kind, audience, _ = by_source[key]
        allowed = {"task"} if i < task_count else {"example", "troubleshooting", "reference"}
        require(config["audience"] in audience and kind in allowed,
                f"Wrong audience or section kind at {key}")
        selected.add(key)
    import layout
    layout.check_selection("player", "player", {"task"}, by_source, selected | links)
    return contents, queue, task_count, selected, links


@cache
def highlight_option():
    help_text = subprocess.check_output([pandoc(), "--help"])
    return "--syntax-highlighting=none" if b"--syntax-highlighting=" in help_text else "--no-highlight"


def render(blocks, output_format="html5"):
    doc = {"pandoc-api-version": document(INDEX)["pandoc-api-version"],
           "meta": {}, "blocks": blocks}
    return subprocess.check_output(
        [pandoc(), "-f", "json", "-t", output_format, "--wrap=none", highlight_option()],
        input=json.dumps(doc), encoding="utf-8")



def inputs(description, parser=None):
    parser = parser or argparse.ArgumentParser(description=description)
    parser.add_argument("--settings", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="Dedicated generated directory")
    return parser


def check_output(root, out):
    """Allow generated data outside the checkout or under an ignored directory."""
    target = out.resolve()
    require(not out.is_symlink() and not target.is_relative_to(Path(__file__).resolve().parents[1]),
            "Choose a dedicated output directory outside the plugin")
    require(target != root and not root.is_relative_to(target), "Keep output separate from project sources")
    if (root / ".git").exists() and target.is_relative_to(root):
        require(subprocess.run(["git", "-C", root, "check-ignore", "-q", "--",
                                target / ".documentation.json"]).returncode == 0,
                "Choose ignored output or a path outside the Project")


def load(args, *, allow_missing_index=False):
    global ROOT, INDEX, SETTINGS
    SETTINGS = json.loads(args.settings.read_text(encoding="utf-8"))
    ROOT = Path(SETTINGS["repo"]).resolve(strict=True)
    INDEX = (ROOT / SETTINGS["documentation"]["index"]).resolve(strict=not allow_missing_index)
    require(INDEX.is_relative_to(ROOT) and (INDEX.is_file() or allow_missing_index and not INDEX.exists()) and INDEX.parent != ROOT,
            "Expected an index inside a documentation directory")
    require(not args.out.resolve().is_relative_to(INDEX.parent), "Keep generated files outside the source tree")
    check_output(ROOT, args.out)
    return SETTINGS["review"]


def sources():
    files = sorted(INDEX.parent.rglob("*.md"))
    if (ROOT / "README.md").is_file():
        files.insert(0, ROOT / "README.md")
    for path in files:
        require(path.resolve().is_relative_to(ROOT) and not path.is_symlink(), f"Review linked source {path}")
    return files


def fingerprint():
    digest = sha256(json.dumps(SETTINGS, sort_keys=True).encode())
    if (ROOT / ".git").exists():
        from ticket import snapshot
        digest.update(snapshot(ROOT)["fingerprint"].encode())
    paths = sources()
    if "modules" in SETTINGS["documentation"]:
        import layout
        selection = SETTINGS["documentation"]["modules"]
        if selection == "maven":
            paths.append(ROOT / "pom.xml")
        for module in layout.modules(selection).values():
            intro = module / "README.md"
            require(intro.is_file() and not intro.is_symlink(), f"Missing module introduction {intro}")
            paths.append(intro)
    for field in ("player_edition", "handbooks"):
        if field in SETTINGS["documentation"]:
            paths.append(resolve(ROOT / "README.md", SETTINGS["documentation"][field])[0])
    if "junit_sources" in SETTINGS["documentation"] or "check_sources" in SETTINGS["documentation"]:
        import test_links
        paths.extend(sorted(test_links.sources()))
    for path in paths:
        digest.update(str(path.relative_to(ROOT)).encode() + b"\0" + sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def write(out, files, *, extend=False):
    """Replace only outputs previously generated by this stage and still unedited."""
    out.mkdir(parents=True, exist_ok=True)
    marker = out / ".documentation.json"
    require(not marker.is_symlink(), "Invalid output manifest")
    previous = json.loads(marker.read_text(encoding="utf-8")) if marker.is_file() else {}
    require(not previous or previous.keys() == files.keys() or extend and previous.keys() < files.keys(),
            "Use a fresh output directory for another stage or edition set")
    for name in set(previous) | set(files):
        path = out / name
        require(Path(name).name == name and not path.is_symlink(), f"Unsafe output {name}")
        require(not path.exists() or sha256(path.read_bytes()).hexdigest() == previous.get(name),
                f"Preserve existing or edited file {path}. Choose a fresh directory.")
    for name, value in files.items():
        (out / name).write_text(value, encoding="utf-8")
    marker.write_text(json.dumps({name: sha256((out / name).read_bytes()).hexdigest() for name in files}))
    print(", ".join(str(out / name) for name in files))


def local(target, out, anchor=""):
    return quote(Path(os.path.relpath(target, out)).as_posix()) + ("#" + quote(anchor) if anchor else "")


def check_link(origin, url):
    u = urlsplit(url)
    if u.scheme in ("https", "http", "mailto"):
        return
    path, anchor = resolve(origin, url)
    if not anchor:
        return
    if path.suffix == ".md":
        section(path, anchor)
    else:
        span = re.fullmatch(r"L(\d+)(?:-L(\d+))?", anchor)
        require(span and 0 < int(span[1]) <= int(span[2] or span[1]) <= len(path.read_bytes().splitlines()),
                f"Invalid line reference {url}")


def check_sources():
    rules = rule_rows("functional-specification")
    checks = rule_rows("verification-by-rule")
    require(rules and rules.keys() == checks.keys(),
            f"Match rule and verification IDs. Difference {sorted(rules.keys() ^ checks.keys())}")
    catalog()
    for path in sources():
        for node in nodes(document(path)["blocks"]):
            if node.get("t") in ("Link", "Image"):
                check_link(path, node["c"][-1][0])
    import layout
    layout.check()
    if "specification" in SETTINGS["documentation"]:
        import product
        product.check_navigation()
    return rules, checks


def input_hashes(paths):
    return {str(p.resolve()):sha256(p.read_bytes()).hexdigest() for p in paths if p is not None}


def json_text(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"

