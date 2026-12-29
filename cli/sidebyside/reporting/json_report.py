from collections import Counter
from datetime import datetime, timezone

from pydantic import BaseModel

from sidebyside.agent.loop import AgentOutcome
from sidebyside.models import CapturedResponse, Difference, Outcome, RequestResult, TestRequest
from sidebyside.secret_filter import hide_secrets

REPORT_FORMAT_VERSION = 1


class ReportEntry(BaseModel):
    request: TestRequest
    outcome: Outcome
    old: CapturedResponse
    new: CapturedResponse
    differences: list[Difference]


class ReportTotals(BaseModel):
    same: int
    changed: int
    crashed: int


class AgentSection(BaseModel):
    stopped_because: str
    summary: str | None
    ai_guess: str | None
    ai_calls: int
    cost_usd: float


class Report(BaseModel):
    format_version: int = REPORT_FORMAT_VERSION
    created_at: datetime
    totals: ReportTotals
    entries: list[ReportEntry]
    agent: AgentSection | None = None


def build_report(
    results: list[RequestResult], agent_outcome: AgentOutcome | None = None, now: datetime | None = None
) -> Report:
    counts = Counter(result.outcome for result in results)
    return Report(
        created_at=now or datetime.now(timezone.utc),
        totals=ReportTotals(same=counts["same"], changed=counts["changed"], crashed=counts["crashed"]),
        entries=[to_entry(result) for result in results],
        agent=to_agent_section(agent_outcome) if agent_outcome is not None else None,
    )


def to_entry(result: RequestResult) -> ReportEntry:
    return ReportEntry(
        request=result.request,
        outcome=result.outcome,
        old=hide_response_secrets(result.old),
        new=hide_response_secrets(result.new),
        differences=[hide_difference_secrets(difference) for difference in result.differences],
    )


def to_agent_section(outcome: AgentOutcome) -> AgentSection:
    report = outcome.finish_report
    return AgentSection(
        stopped_because=outcome.stopped_because,
        summary=hide_optional(report.summary if report else None),
        ai_guess=hide_optional(report.likely_cause if report else None),
        ai_calls=outcome.ai_calls,
        cost_usd=outcome.cost_usd,
    )


def hide_response_secrets(response: CapturedResponse) -> CapturedResponse:
    return response.model_copy(update={"body": hide_secrets(response.body), "error": hide_optional(response.error)})


def hide_difference_secrets(difference: Difference) -> Difference:
    return difference.model_copy(
        update={"old_value": hide_optional(difference.old_value), "new_value": hide_optional(difference.new_value)}
    )


def hide_optional(text: str | None) -> str | None:
    return hide_secrets(text) if text is not None else None


def report_to_json(report: Report) -> str:
    return report.model_dump_json(indent=2)