"""Check the repository's Markdown conventions and planning references offline."""
from collections import Counter
from graphlib import TopologicalSorter
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
PLAN = DOCS / "planning"
PRODUCT = DOCS / "product"
DECISIONS = DOCS / "development/decisions"


def read(path):
    return path.read_text(encoding="utf-8")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(values, source):
    counts = Counter(values)
    duplicates = [value for value, count in counts.items() if count > 1]
    require(not duplicates, f"{source}: duplicate IDs {duplicates}")
    return set(counts)


def prose(path):
    """Exclude fenced samples from heading and inline link checks."""
    fence = None
    for number, line in enumerate(read(path).splitlines(), 1):
        marker = line.lstrip()[:3]
        if marker in {"```", "~~~"}:
            if fence is None:
                fence = marker
            elif marker == fence:
                fence = None
        elif fence is None:
            yield number, line
    require(fence is None, f"{path}: unclosed code fence")


def check_links():
    pages = [*ROOT.glob("*.md"), *DOCS.rglob("*.md"), *(ROOT / ".github").rglob("*.md")]
    anchors = {}
    links = []
    for page in pages:
        anchors[page] = set()
        for number, line in prose(page):
            heading = re.match(r"^#{1,6}\s+(.+)", line)
            if heading:
                slug = re.sub(r"[^\w -]", "", heading[1].lower().strip()).replace(" ", "-")
                anchors[page].add(slug)
            for raw in re.findall(r"\]\(([^)]+)\)", line):
                url = urlsplit(raw)
                if not url.scheme and not url.netloc:
                    target = (page.parent / unquote(url.path)).resolve() if url.path else page
                    links.append((target, unquote(url.fragment), f"{page}:{number}: {raw}"))
    for target, fragment, source in links:
        require(target.is_relative_to(ROOT) and target.exists(), f"Missing target at {source}")
        if fragment:
            require(fragment in anchors.get(target, set()), f"Missing heading at {source}")
    print(f"Checked {len(pages)} Markdown files and {len(links)} relative links")


def product_ids(filename, prefix):
    path = PRODUCT / filename
    ids = unique(re.findall(rf"^## ({prefix}-\d+) ", read(path), re.M), path)
    require(ids, f"{path}: no IDs found")
    return ids


def check_planning():
    steps = json.loads(read(PLAN / "tracker.json"))["steps"]
    ids = unique([step["id"] for step in steps], "tracker")
    features = product_ids("features.md", "F")
    cases = product_ids("use-cases.md", "UC")
    actors = product_ids("actors.md", "A")
    decisions = set()
    for path in DECISIONS.glob("D-*.md"):
        require(read(path).startswith(f"# {path.stem} "), f"Wrong decision ID in {path}")
        decisions.add(path.stem)

    references = {"feature_ids": features, "use_case_ids": cases, "decision_ids": decisions,
                  "depends_on": ids}
    paths = {PLAN / step["path"] for step in steps}
    require(paths == set((PLAN / "steps").glob("*.md")), "Tracker and step files differ")
    for step in steps:
        key = step["id"]
        path = PLAN / step["path"]
        require(read(path).startswith(f"# {key} "), f"{key}: wrong heading in {path}")
        for field, known in references.items():
            unknown = unique(step[field], f"{key}.{field}") - known
            require(not unknown, f"{key}.{field}: unknown IDs {unknown}")
        status = step["status"]
        require(status in {"pending", "in_progress", "blocked", "done"}, f"{key}: invalid status")
        if status == "done":
            require(step["completed_on"] and "- [ ]" not in read(path), f"{key}: incomplete record")
        if status == "blocked":
            require(step["blocking_reason"], f"{key}: missing blocker")
    TopologicalSorter({s["id"]: s["depends_on"] for s in steps}).prepare()

    rows = re.findall(r"^\| (F-\d+) / (UC-\d+) [^|\n]+\|([^|\n]+)\|([^|\n]+\|[^|\n]+)\|([^|\n]*)\|$", read(PLAN / "plan.md"), re.M)
    require(unique([r[0] for r in rows], "plan") == features, "Plan feature coverage differs")
    require(unique([r[1] for r in rows], "plan") == cases, "Plan use case coverage differs")
    workflows = read(PRODUCT / "use-cases.md")
    for feature, case, roles, assignments, extra in rows:
        section = workflows.split(f"## {case} ", 1)[1].split("\n## ", 1)[0]
        require(f"**Feature** [{feature} " in section, f"{case}: expected {feature}")
        role_ids = set(re.findall(r"A-\d+", roles))
        require(role_ids and role_ids <= actors, f"{case}: invalid actors")
        linked_roles = {role.upper() for role in re.findall(r"actors\.md#(a-\d+)-", section)}
        require(role_ids == linked_roles, f"{case}: plan and use case actors differ")
        planned = unique(re.findall(r"S\d+", assignments), f"plan {feature}")
        case_steps = unique(re.findall(r"S\d+", assignments + extra), f"plan {case}")
        for field, item, expected in (("feature_ids", feature, planned), ("use_case_ids", case, case_steps)):
            tracked = {s["id"] for s in steps if item in s[field]}
            require(tracked and expected == tracked, f"{item}: plan/tracker difference {expected ^ tracked}")
    print(f"Checked {len(steps)} steps, {len(rows)} coverage rows and {len(decisions)} decisions")


if __name__ == "__main__":
    check_links()
    check_planning()
