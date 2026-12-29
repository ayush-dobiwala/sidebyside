import json
from collections.abc import Callable
from typing import Any

from pydantic import BaseModel, ValidationError

from sidebyside.agent.limits import AgentBudget
from sidebyside.reporting.console_report import format_difference
from sidebyside.models import CapturedResponse, RequestResult, TestRequest
from sidebyside.secret_filter import hide_secrets

MAX_DIFF_LENGTH = 20_000
MAX_ANSWER_LENGTH = 2_000
MAX_BODY_LENGTH = 500

NO_INPUT = {"type": "object", "properties": {}, "additionalProperties": False}


class ToolSpec(BaseModel):
    name: str
    description: str
    input_schema: dict[str, Any]


class ToolOutcome(BaseModel):
    text: str
    is_error: bool = False


class FinishReport(BaseModel):
    summary: str
    likely_cause: str


TOOL_SPECS = [
    ToolSpec(
        name="read_diff",
        description="Read the code change between the old and the new version of the app.",
        input_schema=NO_INPUT,
    ),
    ToolSpec(
        name="list_tried_requests",
        description="List the requests already sent and whether the two versions answered the same.",
        input_schema=NO_INPUT,
    ),
    ToolSpec(
        name="send_request",
        description=(
            "Send one HTTP request to both the old and the new version and get the comparison. "
            "Only the two local versions can be reached, so give a path such as /checkout, not a URL."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Short label for what this request tests."},
                "method": {"type": "string", "enum": ["GET", "POST", "PUT", "PATCH", "DELETE"]},
                "path": {"type": "string", "description": "Path starting with /, for example /checkout."},
                "body": {"description": "JSON body to send, or null for no body."},
            },
            "required": ["name", "method", "path"],
            "additionalProperties": False,
        },
    ),
    ToolSpec(
        name="finish",
        description="Stop testing. Summarise what changed in behaviour and give your best guess at the cause.",
        input_schema={
            "type": "object",
            "properties": {
                "summary": {"type": "string", "description": "What behaved differently, based on the comparisons."},
                "likely_cause": {"type": "string", "description": "Your guess at which code change caused it."},
            },
            "required": ["summary", "likely_cause"],
            "additionalProperties": False,
        },
    ),
]


class AgentToolbox:
    def __init__(
        self,
        diff_text: str,
        run_request: Callable[[TestRequest], RequestResult],
        budget: AgentBudget,
        saved_results: list[RequestResult] | None = None,
    ) -> None:
        self.diff_text = diff_text
        self.run_request = run_request
        self.budget = budget
        self.results: list[RequestResult] = list(saved_results or [])
        self.finish_report: FinishReport | None = None

    def run_tool(self, name: str, tool_input: dict[str, Any]) -> ToolOutcome:
        if name == "read_diff":
            return ToolOutcome(text=shorten(hide_secrets(self.diff_text), MAX_DIFF_LENGTH))
        if name == "list_tried_requests":
            return ToolOutcome(text=self.describe_tried_requests())
        if name == "send_request":
            return self.send_request(tool_input)
        if name == "finish":
            return self.finish(tool_input)
        return ToolOutcome(text=f"Unknown tool: {name}", is_error=True)

    def send_request(self, tool_input: dict[str, Any]) -> ToolOutcome:
        stop_reason = self.budget.stop_reason()
        if stop_reason is not None:
            return ToolOutcome(text=f"Not sent. {stop_reason}. Call finish now.", is_error=True)

        try:
            request = TestRequest.model_validate(tool_input)
        except ValidationError as error:
            return ToolOutcome(text=f"Request not sent, it is invalid: {error}", is_error=True)

        self.budget.record_request()
        result = self.run_request(request)
        self.results.append(result)
        return ToolOutcome(text=describe_result(result))

    def finish(self, tool_input: dict[str, Any]) -> ToolOutcome:
        try:
            self.finish_report = FinishReport.model_validate(tool_input)
        except ValidationError as error:
            return ToolOutcome(text=f"Could not finish: {error}", is_error=True)
        return ToolOutcome(text="Finished.")

    def describe_tried_requests(self) -> str:
        if not self.results:
            return "No requests sent yet."
        lines = [
            f"{number}. {result.request.name} ({result.request.method} {result.request.path}, body {describe_body(result.request.body)}): {result.outcome}"
            for number, result in enumerate(self.results, start=1)
        ]
        return hide_secrets("\n".join(lines))


def describe_result(result: RequestResult) -> str:
    lines = [
        f"Outcome: {result.outcome}",
        f"Old version answered: {describe_answer(result.old)}",
        f"New version answered: {describe_answer(result.new)}",
    ]
    lines += [f"Difference: {format_difference(difference)}" for difference in result.differences]
    return hide_secrets("\n".join(lines))


def describe_body(body: object) -> str:
    return shorten(json.dumps(body, default=str), MAX_BODY_LENGTH)

def describe_body(body: object) -> str:
    return shorten(json.dumps(body, default=str), MAX_BODY_LENGTH)


def describe_answer(answer: CapturedResponse) -> str:
    if answer.error is not None:
        return f"no answer ({answer.error})"
    return f"status {answer.status_code}, body {shorten(answer.body, MAX_ANSWER_LENGTH)}"


def shorten(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n... (cut here, {len(text) - limit} more characters)"