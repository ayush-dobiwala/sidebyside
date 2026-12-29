import shlex
import sys
from pathlib import Path

import httpx
import pytest

from sidebyside.project.app_runner import AppError, running_app
from sidebyside.project.config import Settings

PYTHON = shlex.quote(sys.executable)
FAKE_SERVER = f'{PYTHON} -m http.server "$PORT" --bind 127.0.0.1'


def make_settings(start: str = FAKE_SERVER, build: str | None = None) -> Settings:
    return Settings(start=start, port_variable="PORT", build=build)


def test_starts_the_app_and_stops_it_afterwards(tmp_path: Path) -> None:
    with running_app("old", make_settings(), tmp_path, tmp_path / "old.log") as app:
        assert httpx.get(app.base_url).status_code == 200
    with pytest.raises(httpx.ConnectError):
        httpx.get(app.base_url, timeout=2.0)


def test_stops_the_app_even_after_an_error(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError):
        with running_app("old", make_settings(), tmp_path, tmp_path / "old.log") as app:
            raise RuntimeError("the comparison crashed")
    with pytest.raises(httpx.ConnectError):
        httpx.get(app.base_url, timeout=2.0)


def test_runs_the_build_in_the_app_folder(tmp_path: Path) -> None:
    with running_app("new", make_settings(build="echo built > built.txt"), tmp_path, tmp_path / "new.log"):
        assert (tmp_path / "built.txt").exists()


def test_failed_build_is_a_clear_error_with_the_log(tmp_path: Path) -> None:
    settings = make_settings(build="echo compile error on line 7 && exit 3")
    with pytest.raises(AppError, match="Building the new version failed") as error:
        with running_app("new", settings, tmp_path, tmp_path / "new.log"):
            pass
    assert "compile error on line 7" in str(error.value)


def test_app_that_exits_at_once_is_a_clear_error(tmp_path: Path) -> None:
    with pytest.raises(AppError, match="stopped while starting"):
        with running_app("old", make_settings(start="echo port already in use && exit 1"), tmp_path, tmp_path / "old.log"):
            pass


def test_app_that_never_answers_times_out(tmp_path: Path) -> None:
    with pytest.raises(AppError, match="did not answer"):
        with running_app("old", make_settings(start="sleep 30"), tmp_path, tmp_path / "old.log", startup_timeout=1):
            pass


def test_log_shown_on_failure_hides_secrets(tmp_path: Path) -> None:
    settings = make_settings(start="echo password=hunter2 && exit 1")
    with pytest.raises(AppError) as error:
        with running_app("old", settings, tmp_path, tmp_path / "old.log"):
            pass
    assert "hunter2" not in str(error.value)
    assert "[HIDDEN]" in str(error.value)