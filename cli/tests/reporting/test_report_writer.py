import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from sidebyside.reporting.json_report import build_report
from sidebyside.models import CapturedResponse, Difference, RequestResult, TestRequest
from sidebyside.reporting.report_writer import (
    EMPTY_SLOT,
    SLOT_END,
    SLOT_START,
    ReportTemplateError,
    fill_template,
    load_template,
    write_report,
)

NOW = datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc)
FAKE_TEMPLATE = f"<html><body>{EMPTY_SLOT}</body></html>"


def make_report(new_body: str) -> object:
    request = TestRequest(name="exactly 100", method="POST", path="/checkout", body={"itemPrices": [100]})
    result = RequestResult(
        request=request,
        old=CapturedResponse(status_code=200, body='{"total": 90.00}'),
        new=CapturedResponse(status_code=200, body=new_body),
        differences=[Difference(location="total", kind="changed", old_value="90.00", new_value="100.00")],
    )
    return build_report([result], now=NOW)


def read_slot(html: str) -> dict:
    data = html.split(SLOT_START)[1].split(SLOT_END)[0]
    return json.loads(data)


def test_fills_the_slot_with_the_report() -> None:
    html = fill_template(FAKE_TEMPLATE, make_report('{"total": 100.00}'))
    data = read_slot(html)
    assert data["totals"]["changed"] == 1
    assert data["entries"][0]["differences"][0]["new_value"] == "100.00"


def test_answer_cannot_close_the_script_tag() -> None:
    evil = "</script><script>alert(1)</script>"
    html = fill_template(FAKE_TEMPLATE, make_report(evil))
    assert html.count("</script>") == 1
    assert "<script>alert" not in html
    assert read_slot(html)["entries"][0]["new"]["body"] == evil


def test_template_without_slot_is_an_error() -> None:
    with pytest.raises(ReportTemplateError):
        fill_template("<html></html>", make_report('{"total": 100.00}'))


def test_packaged_template_has_one_empty_slot() -> None:
    assert load_template().count(EMPTY_SLOT) == 1


def test_write_report_creates_the_file(tmp_path: Path) -> None:
    path = tmp_path / "report.html"
    write_report(make_report('{"total": 100.00}'), path)
    assert path.exists()
    assert "__SIDEBYSIDE_REPORT_DATA__" in path.read_text(encoding="utf-8")
    assert EMPTY_SLOT not in path.read_text(encoding="utf-8")