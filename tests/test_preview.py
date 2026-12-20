"""Offline publication, concurrency and deletion checks for PR images."""
import importlib.util
from pathlib import Path
import subprocess
import unittest
from unittest.mock import call, patch

SCRIPT = Path(__file__).resolve().parents[1] / ".github/scripts/preview.py"
spec = importlib.util.spec_from_file_location("preview", SCRIPT)
preview = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preview)

REPO = "owner/project"
SHA = "a" * 40
OLD = "sha256:" + "1" * 64
NEW = "sha256:" + "2" * 64


def index(sha=SHA):
    return {"annotations": {preview.LABEL + "revision": sha,
                            preview.LABEL + "version": "pr-35-" + sha[:12],
                            preview.LABEL + "source": "https://github.com/" + REPO},
            "manifests": [{"platform": {"os": "linux", "architecture": arch}}
                          for arch in ("amd64", "arm64")]}


def version(*tags, digest=OLD):
    return {"id": 123, "name": digest, "metadata": {"container": {"tags": list(tags)}}}


class PreviewTests(unittest.TestCase):
    def setUp(self):
        self.p = preview.Preview(REPO, "User", "35")
        self.marker = self.p.marker(OLD)
        self.api = self.enterContext(patch.object(preview, "api"))
        self.copy = self.enterContext(patch.object(preview, "copy"))
        self.inspect = self.enterContext(patch.object(preview, "inspect", return_value=(NEW, index())))
        self.versions = self.enterContext(patch.object(preview, "versions", return_value=[]))
        self.run = self.enterContext(patch.object(subprocess, "run"))
        self.pr = {"state": "open", "base": {"ref": "develop"},
                   "head": {"sha": SHA, "repo": {"full_name": REPO}}}
        self.api.return_value = self.pr

    def test_promote_exact_index_after_head_recheck(self):
        self.p.publish(SHA, "archive")
        self.assertEqual(self.api.call_args_list, [call(self.p.pr), call(self.p.pr)])
        self.assertEqual(self.copy.call_args_list, [
            call("archive", self.p.image + ":" + self.p.marker(NEW)),
            call(self.p.image + "@" + NEW, self.p.image + ":pr-35")])
        self.versions.assert_called_once_with("users/owner/packages/container/project/versions")

    def test_ignore_unrelated_or_obsolete_build(self):
        for change in ({"state": "closed"}, {"base": {"ref": "main"}},
                       {"head": {"sha": SHA, "repo": {"full_name": "fork/project"}}},
                       {"head": {"sha": "b" * 40, "repo": {"full_name": REPO}}}):
            self.api.return_value = self.pr | change
            self.p.publish(SHA, "archive")
        self.copy.assert_not_called()

    def test_reject_incomplete_or_wrong_image(self):
        bad = index()
        bad["manifests"].pop()
        for value in (bad, index("b" * 40), {}):
            self.inspect.return_value = (NEW, value)
            with self.assertRaises(ValueError):
                self.p.publish(SHA, "archive")
        self.copy.assert_not_called()

    def test_failed_stage_preserves_alias(self):
        self.copy.side_effect = subprocess.CalledProcessError(1, ["skopeo"])
        with self.assertRaises(subprocess.CalledProcessError):
            self.p.publish(SHA, "archive")
        self.assertEqual(self.copy.call_count, 1)
        self.versions.assert_not_called()

    def test_close_during_upload_only_prunes_staged_digest(self):
        staged = version(self.p.marker(NEW), digest=NEW)
        self.versions.return_value = [version(self.marker, self.p.tag), staged]
        self.api.side_effect = [self.pr, self.pr | {"state": "closed"}, staged]
        self.p.publish(SHA, "archive")
        self.assertEqual(self.copy.call_count, 1)
        self.run.assert_called_once_with(["gh", "api", "--method", "DELETE", self.p.path + "/123"],
                                         check=True)

    def test_close_deletes_only_owned_index(self):
        closed = self.pr | {"state": "closed"}
        owned = version(self.marker, self.p.tag)
        self.versions.return_value = [
            version(), version("dev"), version("pr-350"), version("pr-35"), version("pr-35-build-abc"),
            version(self.marker, "latest"), version(self.marker, "beta"), version(self.marker, "0.2.0"),
            version(self.marker, "sha-" + SHA), version(self.marker, "pr-36"), owned]
        self.inspect.return_value = (OLD, index())
        self.api.side_effect = [closed, closed, owned]
        self.p.prune()
        self.inspect.assert_called_once_with(self.p.image + "@" + OLD)
        self.run.assert_called_once_with(["gh", "api", "--method", "DELETE", self.p.path + "/123"],
                                         check=True)

    def test_refresh_does_not_remove_current_digest_or_live_alias(self):
        self.versions.return_value = [version(self.p.marker(NEW), digest=NEW), version(self.marker)]
        self.api.return_value = version(self.marker, self.p.tag)
        self.inspect.return_value = (OLD, index())
        self.p.prune(keep=NEW)
        self.run.assert_not_called()
        self.api.return_value = version(self.marker)
        self.p.prune(keep=NEW)
        self.run.assert_called_once()

    def test_reopen_or_new_shared_tag_prevents_deletion(self):
        closed = self.pr | {"state": "closed"}
        self.versions.return_value = [version(self.marker)]
        self.inspect.return_value = (OLD, index())
        self.api.side_effect = [self.pr, closed, self.pr, closed, closed, version(self.marker, "dev")]
        for _ in range(3):
            self.p.prune()
        self.run.assert_not_called()

    def test_marker_with_foreign_origin_is_rejected(self):
        foreign = index()
        foreign["annotations"][preview.LABEL + "source"] = "https://github.com/other/project"
        self.versions.return_value = [version(self.marker)]
        self.inspect.return_value = (OLD, foreign)
        with self.assertRaises(ValueError):
            self.p.prune(keep=NEW)
        self.run.assert_not_called()
