import importlib.util
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

script = Path(__file__).resolve().parents[1] / ".github/scripts/publish.py"
spec = importlib.util.spec_from_file_location("publish", script)
publish = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publish)


class ReleasePolicyTests(unittest.TestCase):
    def test_channels(self):
        self.assertEqual(publish.target("refs/heads/develop", "abc"), ("sha-abc", "dev", "develop"))
        self.assertEqual(publish.target("refs/tags/v0.2.0-beta.1", "abc"), ("0.2.0-beta.1", "beta", "develop"))
        self.assertEqual(publish.target("refs/tags/v0.2.0", "abc"), ("0.2.0", "latest", "main"))

    def test_rejected_refs(self):
        for ref in ("refs/heads/main", "refs/heads/feature/a", "refs/tags/v1.02.3", "refs/tags/vbeta",
                    "refs/tags/v1.2.3-beta.01", "refs/tags/v1.2.3+meta"):
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                publish.target(ref, "abc")

    def test_release_order(self):
        versions = ["0.1.9", "0.1.10", "0.2.0-beta.2", "0.2.0-beta.10", "0.2.0", "1.0.0"]
        self.assertEqual(sorted(reversed(versions), key=publish.version_key), versions)

    def test_unmerged_stable_commit_cannot_publish(self):
        with patch.dict("os.environ", GITHUB_REPOSITORY="owner/app", GITHUB_REF="refs/tags/v1.0.0"), \
             patch.object(publish.subprocess, "check_output", return_value="abc"), \
             patch.object(publish.subprocess, "run", side_effect=subprocess.CalledProcessError(1, "merge-base")), \
             patch.object(publish, "annotations") as inspect:
            with self.assertRaises(subprocess.CalledProcessError):
                publish.main()
            inspect.assert_not_called()

    def test_older_release_retry_preserves_alias_and_exact_image(self):
        labels = {publish.LABEL + "version": "0.1.0", publish.LABEL + "revision": "abc"}
        with patch.dict("os.environ", GITHUB_REPOSITORY="owner/app", GITHUB_REF="refs/tags/v0.1.0"), \
             patch.object(publish.subprocess, "check_output", return_value="abc"), \
             patch.object(publish, "annotations", side_effect=[labels, {publish.LABEL + "version": "0.2.0"}]), \
             patch.object(publish.subprocess, "run") as run:
            publish.main()
            run.assert_called_once_with(["git", "merge-base", "--is-ancestor", "abc", "refs/remotes/origin/main"], check=True)
