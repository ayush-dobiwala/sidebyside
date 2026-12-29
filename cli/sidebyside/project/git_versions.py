import subprocess
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path


class GitError(Exception):
    pass


def run_git(args: list[str], folder: Path) -> str:
    try:
        completed = subprocess.run(["git", *args], cwd=folder, capture_output=True, text=True, check=False)
    except FileNotFoundError as error:
        raise GitError("git is not installed, or it is not on your PATH.") from error
    if completed.returncode != 0:
        raise GitError(f"git {' '.join(args)} failed:\n{completed.stderr.strip()}")
    return completed.stdout.strip()


def find_repo_root(folder: Path) -> Path:
    try:
        return Path(run_git(["rev-parse", "--show-toplevel"], folder))
    except GitError as error:
        raise GitError(f"{folder} is not inside a Git repository.") from error


def resolve_commit(ref: str, repo: Path) -> str:
    if ref.startswith("-"):
        raise GitError(f"'{ref}' is not a valid branch or commit name.")
    try:
        return run_git(["rev-parse", "--verify", f"{ref}^{{commit}}"], repo)
    except GitError as error:
        raise GitError(f"'{ref}' is not a branch, tag or commit in this repository.") from error


def same_place_in(worktree: Path, repo: Path, folder: Path) -> Path:
    return worktree / folder.resolve().relative_to(repo.resolve())


@contextmanager
def checked_out(ref: str, repo: Path) -> Iterator[Path]:
    commit = resolve_commit(ref, repo)
    with tempfile.TemporaryDirectory(prefix="sidebyside-") as parent:
        folder = Path(parent) / "code"
        run_git(["worktree", "add", "--detach", str(folder), commit], repo)
        try:
            yield folder
        finally:
            remove_worktree(folder, repo)


def remove_worktree(folder: Path, repo: Path) -> None:
    subprocess.run(["git", "worktree", "remove", "--force", str(folder)], cwd=repo, capture_output=True, check=False)
    subprocess.run(["git", "worktree", "prune"], cwd=repo, capture_output=True, check=False)