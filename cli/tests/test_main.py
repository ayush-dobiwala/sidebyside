from pathlib import Path

import pytest
from typer.testing import CliRunner

from sidebyside.main import app

runner = CliRunner()

NOBODY_OLD = "http://localhost:1"
NOBODY_NEW = "http://localhost:2"


@pytest.fixture
def diff_file(tmp_path: Path) -> Path:
    path = tmp_path / "change.diff"
    path.write_text("- >= 0\n+ > 0\n")
    return path


def test_agent_sends_nothing_when_the_user_says_no(diff_file: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-not-real")
    result = runner.invoke(app, ["agent", "--diff", str(diff_file)], input="n\n")
    assert result.exit_code == 2
    assert "Nothing was sent." in result.output


def test_agent_needs_an_api_key(diff_file: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    result = runner.invoke(app, ["agent", "--diff", str(diff_file)])
    assert result.exit_code == 2
    assert "ANTHROPIC_API_KEY" in result.output


def test_agent_refuses_a_remote_url(diff_file: Path) -> None:
    result = runner.invoke(app, ["agent", "--diff", str(diff_file), "--new-url", "https://example.com"])
    assert result.exit_code == 2


def test_agent_stops_on_a_broken_requests_file(diff_file: Path, tmp_path: Path) -> None:
    broken = tmp_path / "requests.json"
    broken.write_text("{not json")
    result = runner.invoke(app, ["agent", "--diff", str(diff_file), "--requests", str(broken)])
    assert result.exit_code == 2

@pytest.fixture
def requests_file(tmp_path: Path) -> Path:
    path = tmp_path / "requests.json"
    path.write_text('[{"name": "exactly 100", "method": "POST", "path": "/checkout", "body": {"itemPrices": [100]}}]')
    return path


def test_compare_writes_an_html_report(requests_file: Path, tmp_path: Path) -> None:
    report = tmp_path / "report.html"
    result = runner.invoke(
        app,
        ["compare", "--requests", str(requests_file), "--old-url", NOBODY_OLD, "--new-url", NOBODY_NEW, "--report", str(report)],
    )
    assert result.exit_code == 1
    assert "Report written to" in result.output
    assert '"crashed": 1' in report.read_text(encoding="utf-8")


def test_compare_fails_when_the_report_cannot_be_written(requests_file: Path, tmp_path: Path) -> None:
    report = tmp_path / "missing-folder" / "report.html"
    result = runner.invoke(
        app,
        ["compare", "--requests", str(requests_file), "--old-url", NOBODY_OLD, "--new-url", NOBODY_NEW, "--report", str(report)],
    )
    assert result.exit_code == 2
    assert "Could not write the report" in result.output