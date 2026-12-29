from pathlib import Path

import pytest
from typer.testing import CliRunner

from sidebyside.project.config import load_settings
from sidebyside.project.init_command import STARTER_SETTINGS, InitError, write_starter_settings
from sidebyside.main import app

runner = CliRunner()


def test_starter_file_passes_the_settings_check(tmp_path: Path) -> None:
    path = write_starter_settings(tmp_path)
    settings = load_settings(path)
    assert settings.start == "npm start"
    assert settings.port_variable == "PORT"
    assert settings.requests is None


def test_does_not_replace_an_existing_file(tmp_path: Path) -> None:
    path = tmp_path / "sidebyside.yml"
    path.write_text("start: my own setting\n", encoding="utf-8")
    with pytest.raises(InitError, match="already exists"):
        write_starter_settings(tmp_path)
    assert path.read_text(encoding="utf-8") == "start: my own setting\n"


def test_force_replaces_an_existing_file(tmp_path: Path) -> None:
    path = tmp_path / "sidebyside.yml"
    path.write_text("start: my own setting\n", encoding="utf-8")
    write_starter_settings(tmp_path, force=True)
    assert path.read_text(encoding="utf-8") == STARTER_SETTINGS


def test_init_command_creates_the_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["init"])
    assert result.exit_code == 0
    assert (tmp_path / "sidebyside.yml").exists()


def test_init_command_refuses_to_replace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "sidebyside.yml").write_text("start: mine\n", encoding="utf-8")
    result = runner.invoke(app, ["init"])
    assert result.exit_code == 2
    assert "--force" in result.output