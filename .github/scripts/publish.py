"""Publish one tested commit, then advance its eligible GHCR channel."""
import json
import os
import re
import subprocess

NUMBER = r"(0|[1-9][0-9]*)"
VERSION = re.compile(rf"{NUMBER}\.{NUMBER}\.{NUMBER}(?:-beta\.{NUMBER})?")
LABEL = "org.opencontainers.image."


def version_key(version):
    match = VERSION.fullmatch(version)
    if not match or len(version) > 128:
        raise ValueError(f"Expected X.Y.Z or X.Y.Z-beta.N, got {version!r}")
    major, minor, patch, beta = match.groups()
    return int(major), int(minor), int(patch), beta is None, int(beta or 0)


def target(ref, sha):
    if ref == "refs/heads/develop":
        return "sha-" + sha, "dev", "develop"
    if not ref.startswith("refs/tags/v"):
        raise ValueError(f"Unsupported publication ref {ref!r}")
    version = ref.removeprefix("refs/tags/v")
    _, _, _, stable, _ = version_key(version)
    return (version, "latest", "main") if stable else (version, "beta", "develop")


def annotations(image):
    result = subprocess.run(["docker", "buildx", "imagetools", "inspect", "--raw", image],
                            capture_output=True, text=True)
    if result.returncode:
        message = result.stderr.strip()
        if "manifest unknown" in message.lower() or message.endswith(": not found"):
            return None
        raise RuntimeError(message)
    return json.loads(result.stdout).get("annotations", {})


def main():
    repo = os.environ["GITHUB_REPOSITORY"].lower()
    image = "ghcr.io/" + repo
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    version, channel, branch = target(os.environ["GITHUB_REF"], sha)
    remote = "refs/remotes/origin/" + branch
    subprocess.run(["git", "merge-base", "--is-ancestor", sha, remote], check=True)
    exact = image + ":" + version
    existing = annotations(exact)
    if existing is None:
        subprocess.run(["docker", "buildx", "build", "--platform", "linux/amd64,linux/arm64",
                        "--build-arg", "APP_VERSION=" + version, "--build-arg", "REVISION=" + sha,
                        "--label", LABEL + "source=https://github.com/" + repo,
                        "--annotation", "index:" + LABEL + "revision=" + sha,
                        "--annotation", "index:" + LABEL + "version=" + version,
                        "--annotation", "index:" + LABEL + "source=https://github.com/" + repo,
                        "--tag", exact, "--push", "."], check=True)
    elif existing.get(LABEL + "revision") != sha or existing.get(LABEL + "version") != version:
        raise RuntimeError(f"Published tag {exact} already identifies a different build")

    alias = image + ":" + channel
    if channel == "dev":
        tip = subprocess.check_output(["git", "rev-parse", remote], text=True).strip()
        if tip != sha:
            print("A newer develop commit is available. Keeping the dev channel.")
            return
    else:
        current = annotations(alias)
        if current is not None and version_key(current[LABEL + "version"]) >= version_key(version):
            print(f"{alias} already points to this version or a newer one.")
            return
    subprocess.run(["docker", "buildx", "imagetools", "create", "--tag", alias, exact], check=True)


if __name__ == "__main__":
    main()
