"""Bounded, non-executing clone and source discovery."""

import os
import re
import signal
import subprocess
import time
from pathlib import Path

from app.core.config import settings

IGNORE = {
    ".git",
    "node_modules",
    "venv",
    ".venv",
    "__pycache__",
    "dist",
    "build",
    "vendor",
}
EXTENSIONS = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
URL = re.compile(
    r"https://github\.com/([A-Za-z0-9][A-Za-z0-9-]{0,38})/([A-Za-z0-9_.-]{1,100})/?",
    re.ASCII,
)


def canonical_url(value: str) -> str:
    match = URL.fullmatch(value.strip())
    if not match:
        raise ValueError("Use a public https://github.com/owner/repository URL")
    owner, repo = match.groups()
    repo = repo.removesuffix(".git")
    if repo in {"", ".", ".."}:
        raise ValueError("Invalid repository name")
    return f"https://github.com/{owner}/{repo}.git"


def size(root: Path) -> int:
    total = 0
    for directory, _, names in os.walk(root, followlinks=False):
        for name in names:
            try:
                total += (Path(directory) / name).lstat().st_size
            except FileNotFoundError:
                continue
    return total


def clone(url: str, dest: Path) -> None:
    """Clone with no prompts, redirects, hooks, submodules or user Git config."""
    url = canonical_url(url)
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(dest.parent),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_ASKPASS": "/bin/false",
        "GIT_ALLOW_PROTOCOL": "https",
        "GIT_LFS_SKIP_SMUDGE": "1",
    }
    command = [
        "git",
        "-c",
        "http.followRedirects=false",
        "-c",
        "core.hooksPath=/dev/null",
        "-c",
        "credential.helper=",
        "-c",
        "protocol.file.allow=never",
        "clone",
        "--depth",
        "1",
        "--single-branch",
        "--no-tags",
        "--no-recurse-submodules",
        "--",
        url,
        str(dest),
    ]
    with subprocess.Popen(
        command,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    ) as proc:
        deadline = time.monotonic() + settings.clone_timeout
        try:
            while proc.poll() is None:
                if time.monotonic() > deadline:
                    raise ValueError("Repository clone timed out")
                if size(dest) > settings.max_repo_bytes:
                    raise ValueError("Repository exceeds size limit")
                time.sleep(0.25)
            if proc.returncode:
                raise ValueError(
                    "Clone failed: repository must be public and accessible"
                )
            if size(dest) > settings.max_repo_bytes:
                raise ValueError("Repository exceeds size limit")
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()


def source_revision(root: Path) -> str | None:
    """Read the cloned commit for provenance; non-Git test fixtures have none."""
    if not (root / ".git").is_dir():
        return None
    result = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
        timeout=5,
        env={
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": "/dev/null",
        },
    )
    revision = result.stdout.strip()
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Repository revision could not be identified")
    return revision


def sources(root: Path) -> list[Path]:
    files = []
    for directory, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = sorted(
            d
            for d in dirs
            if d not in IGNORE and not (Path(directory) / d).is_symlink()
        )
        for name in sorted(names):
            path = Path(directory) / name
            if not path.is_symlink() and path.is_file() and path.suffix in EXTENSIONS:
                if path.stat().st_size <= settings.max_file_bytes:
                    files.append(path)
                    if len(files) > settings.max_files:
                        raise ValueError(
                            "Repository exceeds supported file count limit"
                        )
    return files
