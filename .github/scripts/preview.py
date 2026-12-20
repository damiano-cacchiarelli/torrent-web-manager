"""Publish or retire one PR preview. Run under the per-PR Actions concurrency group."""
import hashlib
import json
import os
import re
import subprocess


LABEL = "org.opencontainers.image."


def api(path):
    return json.loads(subprocess.check_output(["gh", "api", path]))


def versions(path):
    # Finish pagination before deleting anything, so page boundaries cannot shift.
    data = subprocess.check_output(["gh", "api", "--paginate", path + "?per_page=100",
                                    "--jq", ".[] | @json"])
    return [json.loads(line) for line in data.splitlines()]


def inspect(reference):
    data = subprocess.check_output(["skopeo", "inspect", "--raw", reference])
    return "sha256:" + hashlib.sha256(data).hexdigest(), json.loads(data)


def copy(source, destination):
    subprocess.run(["skopeo", "copy", "--all", "--preserve-digests", source, destination], check=True)


class Preview:
    def __init__(self, repo, owner_type, number):
        self.repo = repo.lower()
        owner, package = self.repo.split("/")
        namespace = {"User": "users", "Organization": "orgs"}[owner_type]
        self.path = f"{namespace}/{owner}/packages/container/{package}/versions"
        if not re.fullmatch(r"[1-9][0-9]*", number):
            raise ValueError("Invalid PR number")
        self.pr = f"repos/{self.repo}/pulls/{number}"
        self.tag = "pr-" + number
        self.image = "docker://ghcr.io/" + self.repo

    def current(self, sha):
        pr = api(self.pr)
        if pr["base"]["ref"] != "develop":
            return False
        if not sha:
            return pr["state"] == "closed"
        head = pr["head"]
        return (pr["state"] == "open" and head["sha"] == sha
                and (head["repo"] or {}).get("full_name", "").lower() == self.repo)

    def verify(self, index, sha):
        labels = index.get("annotations", {})
        platforms = [item.get("platform", {}) for item in index.get("manifests", [])]
        if (not re.fullmatch("[0-9a-f]{40}", sha)
                or labels.get(LABEL + "revision") != sha
                or labels.get(LABEL + "source") != "https://github.com/" + self.repo
                or labels.get(LABEL + "version") != f"{self.tag}-{sha[:12]}"
                or len(platforms) != 2
                or {(p.get("os"), p.get("architecture")) for p in platforms}
                != {("linux", "amd64"), ("linux", "arm64")}):
            raise ValueError("Unexpected preview source, version, revision or platforms")

    def marker(self, digest):
        return f"{self.tag}-build-{digest.removeprefix('sha256:')}"

    def publish(self, sha, archive):
        if not self.current(sha):
            print("Skipping obsolete or closed PR build.")
            return
        digest, index = inspect(archive)
        self.verify(index, sha)
        # Keep a digest-specific ownership tag when the moving alias advances.
        copy(archive, self.image + ":" + self.marker(digest))
        staged = self.image + "@" + digest
        if inspect(staged)[0] != digest:
            raise RuntimeError("Staged digest mismatch")
        if not self.current(sha):
            print("PR changed during upload. Keeping the last successful alias.")
            self.prune(only=digest)
            return
        alias = self.image + ":" + self.tag
        copy(staged, alias)
        if inspect(alias)[0] != digest:
            raise RuntimeError("Published digest mismatch")
        print(f"Published {alias} at {digest} for {sha}")
        self.prune(keep=digest)

    def owned(self, version, digest):
        if version["name"] != digest or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
            return False
        tags = set(version["metadata"]["container"]["tags"])
        # A GHCR DELETE removes the entire version, including every other tag.
        return tags in ({self.marker(digest)}, {self.marker(digest), self.tag})

    def prune(self, *, keep=None, only=None):
        closing = not keep and not only
        if closing and not self.current(None):
            print("PR reopened or retargeted. Skipping cleanup.")
            return
        for version in versions(self.path):
            digest = version["name"]
            if digest == keep or (only and digest != only) or not self.owned(version, digest):
                continue
            actual, index = inspect(self.image + "@" + digest)
            if actual != digest:
                raise RuntimeError("Unexpected registry digest during cleanup")
            self.verify(index, index["annotations"][LABEL + "revision"])
            if closing and not self.current(None):
                return
            path = f"{self.path}/{int(version['id'])}"
            fresh = api(path)
            if not self.owned(fresh, digest):
                continue
            if not closing and self.tag in fresh["metadata"]["container"]["tags"]:
                continue
            print(f"Retiring {self.tag} index {digest}")
            subprocess.run(["gh", "api", "--method", "DELETE", path], check=True)


if __name__ == "__main__":
    preview = Preview(os.environ["GITHUB_REPOSITORY"], os.environ["OWNER_TYPE"], os.environ["PR"])
    if os.environ["SHA"]:
        preview.publish(os.environ["SHA"], "oci-archive:" + os.environ["RUNNER_TEMP"] + "/preview/preview.tar")
    else:
        preview.prune()
