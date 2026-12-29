import json
from datetime import datetime, timezone

from sidebyside.agent.loop import AgentOutcome
from sidebyside.agent.tools import FinishReport
from sidebyside.reporting.json_report import build_report, report_to_json
from sidebyside.models import CapturedResponse, Difference, RequestResult, TestRequest

NOW = datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc)


def make_result(name: str, old_body: str, new_body: str, differences: list[Difference]) -> RequestResult:
    request = TestRequest(name=name, method="POST", path="/checkout", body={"itemPrices": [100]})
    old = CapturedResponse(status_code=200, body=old_body)
    new = CapturedResponse(status_code=200, body=new_body)
    return RequestResult(request=request, old=old, new=new, differences=differences)


SAME = make_result("50", '{"total": 50.00}', '{"total": 50.00}', [])
CHANGED = make_result(
    "exactly 100",
    '{"total": 90.00}',
    '{"total": 100.00}',
    [Difference(location="total", kind="changed", old_value="90.00", new_value="100.00")],
)


def test_report_counts_each_outcome() -> None:
    report = build_report([SAME, CHANGED, CHANGED], now=NOW)
    assert (report.totals.same, report.totals.changed, report.totals.crashed) == (1, 2, 0)
    assert [entry.outcome for entry in report.entries] == ["same", "changed", "changed"]


def test_report_json_keeps_money_as_exact_text() -> None:
    data = json.loads(report_to_json(build_report([CHANGED], now=NOW)))
    assert data["format_version"] == 1
    assert data["created_at"] == "2026-12-28T12:00:00Z"
    assert data["entries"][0]["differences"][0]["new_value"] == "100.00"
    assert data["entries"][0]["new"]["body"] == '{"total": 100.00}'
    assert data["agent"] is None


def test_report_hides_secrets_in_answers_and_differences() -> None:
    leaky = make_result(
        "login",
        '{"token": "old"}',
        "password=hunter2",
        [Difference(location="note", kind="changed", old_value="api_key=abc123", new_value="ok")],
    )
    text = report_to_json(build_report([leaky], now=NOW))
    assert "hunter2" not in text
    assert "abc123" not in text


def test_report_labels_the_ai_part_as_a_guess() -> None:
    outcome = AgentOutcome(
        results=[CHANGED],
        finish_report=FinishReport(summary="100 lost its discount", likely_cause=">= became >"),
        stopped_because="The AI finished.",
        cost_usd=0.0009,
        ai_calls=3,
    )
    report = build_report(outcome.results, outcome, now=NOW)
    assert report.agent is not None
    assert report.agent.ai_guess == ">= became >"
    assert report.agent.stopped_because == "The AI finished."


def test_agent_section_works_when_the_ai_never_finished() -> None:
    outcome = AgentOutcome(results=[], finish_report=None, stopped_because="Reached the limit of 2 requests", cost_usd=0.0, ai_calls=3)
    report = build_report([], outcome, now=NOW)
    assert report.agent.summary is None
    assert report.agent.ai_guess is None