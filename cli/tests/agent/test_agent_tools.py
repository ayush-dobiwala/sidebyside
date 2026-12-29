from sidebyside.agent.limits import AgentBudget, AgentLimits
from sidebyside.agent.tools import AgentToolbox
from sidebyside.models import CapturedResponse, Difference, RequestResult, TestRequest


def fake_run_request(request: TestRequest) -> RequestResult:
    old = CapturedResponse(status_code=200, body='{"total": 90.00}')
    new = CapturedResponse(status_code=200, body='{"total": 100.00}')
    difference = Difference(location="total", kind="changed", old_value="90.00", new_value="100.00")
    return RequestResult(request=request, old=old, new=new, differences=[difference])


def make_toolbox(max_requests: int = 20) -> AgentToolbox:
    budget = AgentBudget(AgentLimits(max_requests=max_requests))
    return AgentToolbox(diff_text="- >= 0\n+ > 0", run_request=fake_run_request, budget=budget)


VALID_REQUEST = {"name": "exactly 100", "method": "POST", "path": "/checkout", "body": {"itemPrices": [100]}}


def test_read_diff_hides_secrets() -> None:
    budget = AgentBudget(AgentLimits())
    toolbox = AgentToolbox(diff_text="password=hunter2", run_request=fake_run_request, budget=budget)
    assert toolbox.run_tool("read_diff", {}).text == "password=[HIDDEN]"


def test_send_request_returns_the_comparison_and_records_it() -> None:
    toolbox = make_toolbox()
    outcome = toolbox.run_tool("send_request", VALID_REQUEST)
    assert not outcome.is_error
    assert "Difference: total: 90.00 -> 100.00" in outcome.text
    assert len(toolbox.results) == 1
    assert toolbox.budget.requests_sent == 1


def test_full_url_is_refused_and_nothing_is_sent() -> None:
    toolbox = make_toolbox()
    outcome = toolbox.run_tool("send_request", {**VALID_REQUEST, "path": "https://example.com"})
    assert outcome.is_error
    assert toolbox.results == []
    assert toolbox.budget.requests_sent == 0


def test_request_limit_stops_sending() -> None:
    toolbox = make_toolbox(max_requests=1)
    toolbox.run_tool("send_request", VALID_REQUEST)
    outcome = toolbox.run_tool("send_request", VALID_REQUEST)
    assert outcome.is_error
    assert "1 requests" in outcome.text
    assert len(toolbox.results) == 1


def test_list_tried_requests() -> None:
    toolbox = make_toolbox()
    assert toolbox.run_tool("list_tried_requests", {}).text == "No requests sent yet."
    toolbox.run_tool("send_request", VALID_REQUEST)
    assert toolbox.run_tool("list_tried_requests", {}).text == '1. exactly 100 (POST /checkout, body {"itemPrices": [100]}): changed'


def test_finish_stores_the_report() -> None:
    toolbox = make_toolbox()
    toolbox.run_tool("finish", {"summary": "Discount lost at 100", "likely_cause": ">= became >"})
    assert toolbox.finish_report is not None
    assert toolbox.finish_report.likely_cause == ">= became >"


def test_unknown_tool_is_an_error() -> None:
    assert make_toolbox().run_tool("run_shell", {"command": "rm -rf /"}).is_error


def test_saved_requests_are_listed_with_their_body_and_do_not_use_the_budget() -> None:
    budget = AgentBudget(AgentLimits())
    saved = fake_run_request(TestRequest(name="saved 50", method="POST", path="/checkout", body={"itemPrices": [50]}))
    toolbox = AgentToolbox(diff_text="", run_request=fake_run_request, budget=budget, saved_results=[saved])
    text = toolbox.run_tool("list_tried_requests", {}).text
    assert 'saved 50 (POST /checkout, body {"itemPrices": [50]})' in text
    assert budget.requests_sent == 0
