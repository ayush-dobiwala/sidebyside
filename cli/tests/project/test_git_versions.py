import subprocess
from pathlib import Path

import pytest

from sidebyside.project.git_versions import GitError, checked_out, find_repo_root, same_place_in


def git(folder: Path, *args: str) -> str:
    completed = subprocess.run(
        ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false", *args],
        cwd=folder,
        capture_output=True,
        text=True,
        check=True,
    )
    return completed.stdout


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    folder = tmp_path / "project"
    (folder / "app").mkdir(parents=True)
    git(folder, "init", "-b", "main")
    (folder / "app" / "rule.txt").write_text("total >= 100\n", encoding="utf-8")
    git(folder, "add", ".")
    git(folder, "commit", "-m", "first version")
    (folder / "app" / "rule.txt").write_text("total > 100\n", encoding="utf-8")
    return folder


def test_old_version_has_the_committed_files(repo: Path) -> None:
    with checked_out("HEAD", repo) as old_folder:
        assert (old_folder / "app" / "rule.txt").read_text(encoding="utf-8") == "total >= 100\n"


def test_my_files_are_not_touched(repo: Path) -> None:
    status_before = git(repo, "status", "--porcelain")
    with checked_out("HEAD", repo):
        pass
    assert (repo / "app" / "rule.txt").read_text(encoding="utf-8") == "total > 100\n"
    assert git(repo, "status", "--porcelain") == status_before


def test_worktree_is_removed_afterwards(repo: Path) -> None:
    with checked_out("HEAD", repo) as old_folder:
        assert old_folder.exists()
    assert not old_folder.exists()
    assert len(git(repo, "worktree", "list").splitlines()) == 1


def test_worktree_is_removed_even_after_an_error(repo: Path) -> None:
    with pytest.raises(RuntimeError):
        with checked_out("HEAD", repo) as old_folder:
            raise RuntimeError("the app crashed")
    assert not old_folder.exists()
    assert len(git(repo, "worktree", "list").splitlines()) == 1


def test_unknown_branch_is_a_clear_error(repo: Path) -> None:
    with pytest.raises(GitError, match="not a branch, tag or commit"):
        with checked_out("no-such-branch", repo):
            pass


def test_rejects_a_name_that_looks_like_an_option(repo: Path) -> None:
    with pytest.raises(GitError, match="not a valid"):
        with checked_out("--output=/tmp/x", repo):
            pass


def test_finds_the_repo_root_from_a_subfolder(repo: Path) -> None:
    assert find_repo_root(repo / "app").resolve() == repo.resolve()


def test_outside_a_repo_is_a_clear_error(tmp_path: Path) -> None:
    with pytest.raises(GitError, match="not inside a Git repository"):
        find_repo_root(tmp_path)


def test_same_place_in_finds_the_subfolder(repo: Path) -> None:
    with checked_out("HEAD", repo) as old_folder:
        app_folder = same_place_in(old_folder, repo, repo / "app")
        assert (app_folder / "rule.txt").exists()