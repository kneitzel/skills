"""Resolve per-project settings with provenance."""

import argparse
import json
from pathlib import Path
import tomllib

HERE = Path(__file__).resolve().parent
SECTIONS = (
    "review_points", "files", "architecture", "behavior", "decisions", "tests",
    "findings", "product_documentation", "repositories", "coverage",
)
MODES = {
    "baseline": ("A", "B", "C"),
    "traceability": ("inferred", "explicit", "hybrid"),
    "test_gaps": ("report", "findings", "propose"),
}
HANDBOOKS = ("user", "integration", "operator", "developer", "specification")
EDITIONS = ("internal", "player", "coverage", *HANDBOOKS)
ANALYSIS = ("classes", "methods", "dependencies", "diagrams",
            "class_coverage", "method_coverage", "line_coverage", "branch_coverage")


def read(path):
    with path.open("rb") as stream:
        return tomllib.load(stream)


def table(name, data, allowed):
    if not isinstance(data, dict):
        raise ValueError(f"{name} must be a table")
    unknown = set(data).difference(allowed)
    if unknown:
        raise ValueError(f"{name} has unknown settings {sorted(unknown)}. Choose from {sorted(allowed)}")


def resolve(workspace, project, run):
    """Apply low to high precedence. Each new default also resets inherited sections."""
    result = {}

    def set_value(key, value, choices, source):
        if value not in choices:
            raise ValueError(f"{source} has invalid {key} {value!r}. Expected one of {choices}")
        result[key] = {"value": value, "source": source}

    defaults = {"presentation": {"default": "C"},
                "analysis": dict.fromkeys(ANALYSIS, True),
                **{name: {"mode": values[2]} for name, values in MODES.items()}}
    for scope, data in (("built-in", defaults), ("workspace", workspace),
                        ("project", project), ("run", run)):
        table(scope, data, ["presentation", "analysis", *MODES])
        analysis = data.get("analysis", {})
        table(f"{scope}.analysis", analysis, ANALYSIS)
        for key, value in analysis.items():
            if not isinstance(value, bool):
                raise ValueError(f"{scope}.analysis.{key} must be a boolean")
            set_value("analysis." + key, value, (True, False), scope + ".analysis." + key)
        presentation = data.get("presentation", {})
        table(f"{scope}.presentation", presentation, ("default", "sections"))
        sections = presentation.get("sections", {})
        table(f"{scope}.presentation.sections", sections, SECTIONS)
        if "default" in presentation:
            for name in ("default", *("sections." + s for s in SECTIONS)):
                set_value("presentation." + name, presentation["default"],
                          ("A", "B", "C"), scope + ".presentation.default")
        for name, value in sections.items():
            set_value("presentation.sections." + name, value, ("A", "B", "C"),
                      scope + ".presentation.sections." + name)
        for name, choices in MODES.items():
            group = data.get(name, {})
            table(scope + "." + name, group, ("mode",))
            if "mode" in group:
                set_value(name + ".mode", group["mode"], choices, scope + "." + name + ".mode")
    return result


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--workspace", type=Path)
    parser.add_argument("--project", type=Path)
    parser.add_argument("--run", type=Path)
    args = parser.parse_args(argv)
    repo = args.repo.resolve(strict=True)
    if not repo.is_dir():
        parser.error("Expected a Project directory")
    shared = Path("docs/agents/documentation/workspace.toml")
    project = repo / "docs/handbooks/documentation.toml"
    workspace = read(args.workspace) if args.workspace else read(shared) if shared.exists() else {}
    prefs = read(args.project) if args.project else read(project) if project.exists() else {}
    docs = prefs.pop("documentation", {})
    build = prefs.pop("build", {})
    table("documentation", docs, ("index", "player_edition", "player_assets", "handbooks", "language", "modules", "topics",
                                    "specification", "assessments", "junit_sources", "check_sources", "continuous", "gap_register"))
    if ("specification" in docs) != ("assessments" in docs):
        parser.error("Configure documentation.specification and documentation.assessments together")
    for field in ("junit_sources", "check_sources"):
        if field in docs:
            patterns = docs[field]
            if not isinstance(patterns, list) or not patterns or not all(
                    isinstance(s, str) and s.strip() and not Path(s).is_absolute()
                    and ".." not in Path(s).parts for s in patterns):
                parser.error(f"Set documentation.{field} to a list of project-relative patterns")
    if not isinstance(docs.get("continuous", False), bool):
        parser.error("Use a boolean for documentation.continuous")
    if docs.get("continuous") and ("specification" not in docs or docs.get("topics")):
        parser.error("Continuous manuals need a central specification and no topic tree")
    if not isinstance(docs.get("topics", False), bool):
        parser.error("Use a boolean for documentation.topics")
    if "modules" in docs and docs["modules"] != "maven":
        names = docs["modules"]
        if not isinstance(names, list) or not names or not all(isinstance(n, str) for n in names):
            parser.error("Use maven or a list of module directories")
    table("build", build, ("editions",))
    language = docs.setdefault("language", "en")
    if language not in ("en", "de"):
        parser.error("Use en or de for documentation.language")
    docs.setdefault("index", "docs/README.md")
    assets = docs.get("player_assets", [])
    if not isinstance(assets,list):
        parser.error("Expected a list of player assets")
    for value in [docs["index"], *assets, *(docs[k] for k in ("player_edition", "handbooks", "specification", "assessments", "gap_register") if k in docs)]:
        if not isinstance(value, str) or not value.strip() or Path(value).is_absolute() or not (repo / value).resolve().is_relative_to(repo):
            parser.error("Use a Project-relative documentation path")
    editions = build.setdefault("editions", ["internal"])
    if (not isinstance(editions, list) or not editions or any(e not in EDITIONS for e in editions)
            or len(editions) != len(set(editions)) or ("player" in editions and "player_edition" not in docs)):
        parser.error("Specify distinct supported editions and configure the player edition if selected")
    if set(editions).intersection(HANDBOOKS) and not docs.get("handbooks"):
        parser.error("Configure documentation.handbooks for the selected editions")
    if docs.get("continuous") and not set(editions).intersection({"user", "player", "operator", "developer", "integration"}):
        parser.error("Select an audience for continuous manuals")
    review = resolve(workspace, prefs, read(args.run) if args.run else {})
    print(json.dumps(dict(project=repo.name, repo=str(repo), documentation=docs, build=build, review=review),
                     indent=2, ensure_ascii=False))
