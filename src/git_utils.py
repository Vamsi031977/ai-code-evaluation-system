"""Small git helpers, via the git CLI (subprocess only, read-only)."""

from __future__ import annotations

import subprocess
from pathlib import Path


def _run_git(args: list[str], cwd: str | Path) -> str | None:
    try:
        proc = subprocess.run(
            ["git", *args], cwd=str(cwd), capture_output=True, text=True, timeout=10)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    return proc.stdout.strip() if proc.returncode == 0 else None


def is_git_repo(path: str | Path) -> bool:
    return _run_git(["rev-parse", "--is-inside-work-tree"], path) == "true"


def get_commit_hash(path: str | Path) -> str | None:
    """Short commit hash of HEAD for the repo containing ``path`` (or None)."""
    path = Path(path)
    directory = path if path.is_dir() else path.parent
    return _run_git(["rev-parse", "--short", "HEAD"], directory)


def read_file_at_commit(repo_path: str | Path, commit: str, file_path: str) -> str:
    """Return the contents of ``file_path`` as it was at ``commit``."""
    out = _run_git(["show", f"{commit}:{file_path}"], repo_path)
    if out is None:
        raise ValueError(f"Cannot read {file_path} at commit {commit}")
    return out
