from sidebyside.agent.loop import run_agent
from sidebyside.agent.limits import AgentBudget, AgentLimits
from sidebyside.agent.tools import AgentToolbox, ToolSpec
from sidebyside.agent.ai_client import AIReply, ToolCall, ToolResult
from sidebyside.models import CapturedResponse, Difference, RequestResult, TestRequest


class FakeAI:
    def __init__(self, replies: list[AIReply]) -> None:
        self.replies = replies
        self.sent_results: list[list[ToolResult]] = []

    def start(self, system: str, message: str, tools: list[ToolSpec]) -> AIReply:
        self.tool_names = [tool.name for tool in tools]
        return self.replies.pop(0)

    def send_tool_results(self, results: list[ToolResult]) -> AIReply:
        self.sent_results.append(results)
        return self.replies.pop(0)


def fake_run_request(request: TestRequest) -> RequestResult:
    old = CapturedResponse(status_code=200, body='{"total": 90.00}')
    new = CapturedResponse(status_code=200, body='{"total": 100.00}')
    difference = Difference(location="total", kind="changed", old_value="90.00", new_value="100.00")
    return RequestResult(request=request, old=old, new=new, differences=[difference])


def call(name: str, tool_input: dict | None = None, call_id: str = "call_1") -> AIReply:
    return AIReply(tool_calls=[ToolCall(id=call_id, name=name, input=tool_input or {})], cost_usd=0.001)


SEND_100 = {"name": "exactly 100", "method": "POST", "path": "/checkout", "body": {"itemPrices": [100]}}
FINISH = {"summary": "Orders of exactly 100 lost the discount", "likely_cause": ">= became >"}


def run(replies: list[AIReply], limits: AgentLimits | None = None) -> tuple:
    budget = AgentBudget(limits or AgentLimits())
    toolbox = AgentToolbox(diff_text="- >= 0\n+ > 0", run_request=fake_run_request, budget=budget)
    ai = FakeAI(replies)
    return run_agent(ai, toolbox, budget), ai


def test_agent_reads_the_diff_sends_a_request_and_finishes() -> None:
    outcome, ai = run([call("read_diff"), call("send_request", SEND_100), call("finish", FINISH)])
    assert outcome.stopped_because == "The AI finished."
    assert outcome.finish_report.likely_cause == ">= became >"
    assert [result.request.name for result in outcome.results] == ["exactly 100"]
    assert outcome.ai_calls == 3
    assert ai.tool_names == ["read_diff", "list_tried_requests", "send_request", "finish"]


def test_tool_results_go_back_with_the_matching_id() -> None:
    outcome, ai = run([call("read_diff", call_id="abc"), call("finish", FINISH)])
    assert ai.sent_results[0][0].tool_call_id == "abc"
    assert ai.sent_results[0][0].text == "- >= 0\n+ > 0"


def test_unknown_tool_is_reported_back_as_an_error() -> None:
    outcome, ai = run([call("run_shell", {"command": "ls"}), call("finish", FINISH)])
    assert ai.sent_results[0][0].is_error


def test_stops_when_the_ai_stops_calling_tools() -> None:
    outcome, _ = run([call("read_diff"), AIReply(text="I think it is fine.")])
    assert outcome.stopped_because == "The AI stopped without calling finish."
    assert outcome.finish_report is None


def test_stops_when_the_reply_has_a_problem() -> None:
    outcome, _ = run([AIReply(problem="Claude declined to continue.")])
    assert outcome.stopped_because == "Claude declined to continue."


def test_stops_at_the_request_limit_even_if_the_ai_keeps_going() -> None:
    replies = [call("send_request", SEND_100) for _ in range(10)]
    outcome, _ = run(replies, AgentLimits(max_requests=3))
    assert "3 requests" in outcome.stopped_because
    assert len(outcome.results) == 3


def test_stops_at_the_cost_limit() -> None:
    expensive = [AIReply(tool_calls=[ToolCall(id="c", name="read_diff", input={})], cost_usd=0.06) for _ in range(5)]
    outcome, _ = run(expensive, AgentLimits(max_cost_usd=0.10))
    assert "cost" in outcome.stopped_because
    assert outcome.ai_calls == 2