"""Offline tests for the advisory documentation review workflow."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / ".github/scripts/docs_impact.py"
spec = importlib.util.spec_from_file_location("docs_impact", SCRIPT)
impact = importlib.util.module_from_spec(spec)
spec.loader.exec_module(impact)


class ReviewTests(unittest.TestCase):
    def test_matching_guide_per_area(self):
        for area, source, guide in [
            ("documentation", ".github/scripts/docs_impact.py", "docs/development/documentation.md"),
            ("api", "src/api/tasks.py", "docs/development/api.md"),
            ("ui", "src/web-ui/app/Dashboard.vue", "docs/user/torrents.md"),
            ("config", ".env.example", "docs/user/configuration.md"),
            ("preview", "compose.preview.yaml", "docs/development/preview-environments.md"),
            ("preview", ".github/scripts/preview.py", "docs/development/preview-environments.md"),
            ("github", ".github/branch-rules.json", "docs/development/github.md"),
            ("storage", "src/services/task_storage.py", "docs/user/backup-restore.md"),
            ("client", "src/clients/base_client.py", "docs/development/architecture.md"),
            ("logging", "src/console_logging.py", "docs/user/troubleshooting.md"),
            ("release", ".github/scripts/publish.py", "docs/development/releases.md"),
            ("testing", "tests/browser_recovery.py", "docs/development/testing.md"),
        ]:
            with self.subTest(area=area):
                files = {source: "M", "docs/planning/tracker.json": "M"}
                self.assertEqual(list(impact.review(files, "")), [(area, None)])
                files[guide] = "M"
                self.assertIn("Guide changed", dict(impact.review(files, ""))[area])

    def test_deletion_and_unrelated_guide(self):
        files = {"src/api/old.py": "D", "docs/development/api.md": "D", "docs/user/torrents.md": "M"}
        self.assertEqual(list(impact.review(files, "")), [("api", None)])

    def test_exception_is_scoped(self):
        files = {"src/main.py": "M", "src/config.py": "M"}
        body = "## Impact\r\nDocs-exception[api]: Only renamed a private helper.\r\n"
        result = dict(impact.review(files, body))
        self.assertIn("Exception recorded", result["api"])
        self.assertIsNone(result["config"])

    def test_ignore_template_and_examples(self):
        template = (SCRIPT.parents[1] / "pull_request_template.md").read_text()
        example = "Docs-exception[api]: Example text."
        for body in [template, f"<!--\n{example}\n-->", f"```text\n{example}\n```",
                     f"> {example}", "Docs-exception[api]:  ", "Docs-exception[api]: <reason>"]:
            with self.subTest(body=body):
                self.assertEqual(list(impact.exceptions(body)), [])

    def test_docs_only(self):
        self.assertEqual(list(impact.review({"docs/user/configuration.md": "A"}, "")), [])


class GitComparisonTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.git("init", "--quiet")
        self.git("config", "user.name", "Docs Test")
        self.git("config", "user.email", "docs@example.invalid")
        self.write("src/api/tasks.py")
        self.commit("initial")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, text=True).strip()

    def write(self, name):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("test\n")

    def commit(self, title):
        self.git("add", ".")
        self.git("commit", "-qm", title)
        return self.git("rev-parse", "HEAD")

    def run_script(self, *args):
        return subprocess.check_output([sys.executable, SCRIPT, *args], cwd=self.root, text=True)

    def test_local_changes_include_both_sides_of_rename_and_untracked_guides(self):
        self.git("mv", "src/api/tasks.py", "src/config.py")
        self.write("docs/user/configuration.md")
        output = self.run_script()
        self.assertIn("Warning: api", output)
        self.assertIn("config: Guide changed", output)

    def test_pr_uses_merge_base_and_never_echoes_body(self):
        self.git("switch", "-qc", "topic")
        self.write("src/api/public.py")
        head = self.commit("add endpoint")
        self.git("switch", "--quiet", "--detach", "HEAD~1")
        self.write("docs/development/api.md")
        base = self.commit("unrelated changes on base")
        event = self.root / "event.json"
        pr = {"head": {"sha": head}, "base": {"sha": base}, "body": None}
        event.write_text(json.dumps({"pull_request": pr}))
        self.assertIn("::warning", self.run_script("--pr-event", event))
        pr["body"] = "Docs-exception[api]: Internal only.\n::error::do not echo"
        event.write_text(json.dumps({"pull_request": pr}))
        output = self.run_script("--pr-event", event)
        self.assertIn("Exception recorded", output)
        self.assertNotIn("::warning", output)
        self.assertNotIn("::error", output)
