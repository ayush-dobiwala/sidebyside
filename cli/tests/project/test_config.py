from pathlib import Path

import pytest

from sidebyside.project.config import SettingsError, load_settings

DEMO_SHOP_SETTINGS = """\
build: ./mvnw package -DskipTests
start: java -jar target/demo-shop.jar
portVariable: SERVER_PORT
healthCheck: /health
requests: sidebyside-requests.json
ignore:
  - timestamp
ai:
  maxRequests: 15
"""


def write_settings(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "sidebyside.yml"
    path.write_text(text, encoding="utf-8")
    return path


def test_reads_the_demo_shop_settings(tmp_path: Path) -> None:
    settings = load_settings(write_settings(tmp_path, DEMO_SHOP_SETTINGS))
    assert settings.build == "./mvnw package -DskipTests"
    assert settings.start == "java -jar target/demo-shop.jar"
    assert settings.port_variable == "SERVER_PORT"
    assert settings.health_check == "/health"
    assert settings.ignore == ["timestamp"]
    assert settings.ai.max_requests == 15


def test_uses_defaults_for_optional_settings(tmp_path: Path) -> None:
    settings = load_settings(write_settings(tmp_path, "start: npm start\nportVariable: PORT\n"))
    assert settings.build is None
    assert settings.health_check == "/"
    assert settings.requests is None
    assert settings.ignore == []
    assert settings.ai.max_requests == 20


def test_requests_path_is_relative_to_the_settings_file(tmp_path: Path) -> None:
    settings = load_settings(write_settings(tmp_path, DEMO_SHOP_SETTINGS))
    assert settings.requests == tmp_path / "sidebyside-requests.json"


def test_rejects_a_misspelled_setting(tmp_path: Path) -> None:
    path = write_settings(tmp_path, "start: npm start\nportVarible: PORT\n")
    with pytest.raises(SettingsError, match="portVarible"):
        load_settings(path)


def test_start_is_required(tmp_path: Path) -> None:
    with pytest.raises(SettingsError, match="start"):
        load_settings(write_settings(tmp_path, "portVariable: PORT\n"))


def test_rejects_a_health_check_that_is_not_a_path(tmp_path: Path) -> None:
    path = write_settings(tmp_path, "start: npm start\nportVariable: PORT\nhealthCheck: https://example.com\n")
    with pytest.raises(SettingsError, match="healthCheck"):
        load_settings(path)


def test_rejects_zero_max_requests(tmp_path: Path) -> None:
    path = write_settings(tmp_path, "start: npm start\nportVariable: PORT\nai:\n  maxRequests: 0\n")
    with pytest.raises(SettingsError):
        load_settings(path)


def test_rejects_broken_yaml(tmp_path: Path) -> None:
    with pytest.raises(SettingsError, match="not valid YAML"):
        load_settings(write_settings(tmp_path, "start: [unclosed\n"))


def test_rejects_an_empty_file(tmp_path: Path) -> None:
    with pytest.raises(SettingsError, match="must contain settings"):
        load_settings(write_settings(tmp_path, ""))


def test_missing_file_suggests_init(tmp_path: Path) -> None:
    with pytest.raises(SettingsError, match="sidebyside init"):
        load_settings(tmp_path / "sidebyside.yml")


def test_does_not_run_python_from_the_file(tmp_path: Path) -> None:
    path = write_settings(tmp_path, 'start: !!python/object/apply:os.system ["echo hacked"]\nportVariable: PORT\n')
    with pytest.raises(SettingsError, match="not valid YAML"):
        load_settings(path)