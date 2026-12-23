"""Flag likely documentation gaps without requiring edits for internal refactors."""
import argparse
from fnmatch import fnmatchcase
import json
from pathlib import Path
import re
import subprocess


# Any matching guide prompts a content review for that area. Keep areas independent.
AREAS = {
    "documentation": ((".github/scripts/docs_impact.py", ".github/scripts/check_docs.py",
                       ".github/workflows/documentation.yml", ".github/pull_request_template.md"),
                      ("docs/development/documentation.md", "docs/development/testing.md")),
    "api": (("src/api/*", "src/main.py"), ("docs/development/api.md",)),
    "ui": (("src/web-ui/*",), ("docs/development/ui-guide.md", "docs/user/torrents.md",
                               "docs/user/media-tasks.md", "docs/user/README.md",
                               "docs/development/internationalization.md")),
    "config": (("src/config.py", "config.yaml.example", ".env.example", "compose.yaml", "Dockerfile"),
               ("docs/user/configuration.md", "docs/user/getting-started.md")),
    "preview": (("compose.preview.yaml", ".github/scripts/preview.py", ".github/workflows/container.yml"),
                ("docs/development/preview-environments.md",)),
    "github": ((".github/scripts/setup_github.py", ".github/branch-rules.json"),
               ("docs/development/github.md",)),
    "storage": (("src/services/task_storage.py",),
                ("docs/user/backup-restore.md", "docs/development/architecture.md",
                 "docs/development/decisions/D-06.md")),
    "client": (("src/clients/*", "src/services/client_manager.py", "src/services/torrent_links.py"),
               ("docs/user/torrents.md", "docs/development/architecture.md",
                "docs/development/decisions/D-*.md")),
    "logging": (("src/console_logging.py",), ("docs/user/troubleshooting.md",)),
    "release": ((".github/scripts/publish.py", ".github/workflows/container.yml"),
                ("docs/development/releases.md", "CHANGELOG.md")),
    "testing": ((".github/workflows/checks.yml", "requirements-dev.txt", "tests/browser_*.py",
                 "tests/live_profile.py"), ("docs/development/testing.md",)),
}


def changes(base, head=None):
    """Include both sides of renames, but never count a removed guide as an update."""
    revisions = ["--merge-base", base]
    if head:
        revisions.append(head)
    raw = subprocess.check_output(["git", "diff", "--no-renames", "--name-status", "-z", *revisions, "--"])
    fields = raw.decode(errors="surrogateescape").split("\0")[:-1]
    files = dict(zip(fields[1::2], fields[::2], strict=True))
    if head is None:
        untracked = subprocess.check_output(["git", "ls-files", "--others", "--exclude-standard", "-z"])
        for path in untracked.decode(errors="surrogateescape").split("\0")[:-1]:
            files[path] = "A"
    return files


def exceptions(body):
    """Only accept standalone, visible lines with an area and a reason."""
    body = re.sub(r"<!--.*?(?:-->|$)", "", body, flags=re.S)
    fence = None
    for line in body.splitlines():
        marker = line.strip()[:3]
        if marker in {"```", "~~~"}:
            if fence is None:
                fence = marker
            elif fence == marker:
                fence = None
        elif fence is None:
            match = re.fullmatch(r"Docs-exception\[([a-z]+)\]:\s*(.+)", line.strip())
            if match and match[2].strip().lower() not in {"n/a", "none", "todo", "tbd", "...", "<reason>"}:
                yield match[1]


def review(files, body):
    justified = set(exceptions(body))
    for area, (sources, guides) in AREAS.items():
        if not any(fnmatchcase(path, pattern) for path in files for pattern in sources):
            continue
        if any(status != "D" and fnmatchcase(path, guide)
               for path, status in files.items() for guide in guides):
            yield area, "Guide changed. Verify its content."
        elif area in justified:
            yield area, "Exception recorded. Review the reason in the PR."
        else:
            yield area, None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--base", default="HEAD", help="Local base ref for a working tree comparison")
    mode.add_argument("--pr-event", type=Path, help="GitHub pull_request event JSON")
    args = parser.parse_args()
    if args.pr_event:
        pr = json.loads(args.pr_event.read_text(encoding="utf-8"))["pull_request"]
        files, body = changes(pr["base"]["sha"], pr["head"]["sha"]), pr.get("body") or ""
    else:
        files, body = changes(args.base), ""

    # Never echo arbitrary filenames or PR text as Actions commands.
    results = list(review(files, body))
    if not results:
        print("No mapped source changes. Review the documentation checklist manually.")
    for area, note in results:
        if note:
            prefix = "::notice title=Documentation review::" if args.pr_event else ""
            print(f"{prefix}{area}: {note}")
        else:
            prefix = "::warning title=Documentation review::" if args.pr_event else "Warning: "
            guides = ", ".join(AREAS[area][1])
            print(f"{prefix}{area} changed. Review {guides} or explain with Docs-exception[{area}]: <reason> in the PR.")


if __name__ == "__main__":
    main()
