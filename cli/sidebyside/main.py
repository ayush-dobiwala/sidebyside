import os
from pathlib import Path
from typing import Annotated

import httpx
import typer

from sidebyside.agent.loop import AgentOutcome, run_agent
from sidebyside.agent.limits import AgentBudget, AgentLimits
from sidebyside.agent.tools import AgentToolbox
from sidebyside.agent.ai_client import DEFAULT_MODEL, AIError, ClaudeClient
from sidebyside.comparison.comparator import compare_responses
from sidebyside.reporting.console_report import print_report
from sidebyside.project.init_command import InitError, write_starter_settings
from sidebyside.reporting.json_report import build_report
from sidebyside.models import RequestResult, TestRequest
from sidebyside.reporting.report_writer import ReportTemplateError, write_report
from sidebyside.comparison.request_loader import RequestFileError, load_requests
from sidebyside.comparison.request_sender import send_request

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}

app = typer.Typer()


@app.callback()
def sidebyside() -> None:
    """Compare how two versions of a web app answer the same requests."""

@app.command()
def init(
    force: Annotated[bool, typer.Option("--force", help="Replace an existing sidebyside.yml.")] = False,
) -> None:
    """Create a starter sidebyside.yml in this folder."""
    try:
        path = write_starter_settings(Path.cwd(), force)
    except InitError as error:
        typer.secho(str(error), fg="red", err=True)
        raise typer.Exit(code=2)
    typer.echo(f"Created {path}")
    typer.echo("Now change 'build', 'start' and 'portVariable' to match your app.")

@app.command()
def compare(
    requests_file: Annotated[Path, typer.Option("--requests", help="JSON file with the requests to send.")],
    old_url: Annotated[str, typer.Option(help="Where the old version is running.")] = "http://localhost:8081",
    new_url: Annotated[str, typer.Option(help="Where the new version is running.")] = "http://localhost:8082",
    timeout: Annotated[float, typer.Option(help="Seconds to wait for each answer.")] = 10.0,
        ignore: Annotated[list[str] | None, typer.Option(help="A field name to ignore, at any depth. Repeat it for more.")] = None,
    report: Annotated[Path | None, typer.Option("--report", help="Also write an HTML report to this file.")] = None,
) -> None:
    """Send every request to both versions and print what changed."""
    check_local_url(old_url)
    check_local_url(new_url)
    ignored = frozenset(ignore or [])
    
    requests = load_requests_or_exit(requests_file)

    with (
        httpx.Client(base_url=old_url, timeout=timeout) as old_client,
        httpx.Client(base_url=new_url, timeout=timeout) as new_client,
    ):
        results = [compare_one(request, old_client, new_client, ignored) for request in requests]
    
    print_report(results)
    if report is not None:
        save_report_or_exit(report, results)

    if any(result.outcome != "same" for result in results):
        raise typer.Exit(code=1)
    
@app.command()
def agent(
    diff_file: Annotated[Path, typer.Option("--diff", help="File with the code change, for example from git diff.")],
    requests_file: Annotated[
        Path | None, typer.Option("--requests", help="JSON file with saved requests to run first. The AI sees them as examples.")
    ] = None,
    old_url: Annotated[str, typer.Option(help="Where the old version is running.")] = "http://localhost:8081",
    new_url: Annotated[str, typer.Option(help="Where the new version is running.")] = "http://localhost:8082",
    timeout: Annotated[float, typer.Option(help="Seconds to wait for each answer.")] = 10.0,
    ignore: Annotated[list[str] | None, typer.Option(help="A field name to ignore, at any depth. Repeat it for more.")] = None,
    max_requests: Annotated[int, typer.Option(help="Most requests the AI may send.")] = 20,
    max_cost: Annotated[float, typer.Option(help="Most US dollars the AI may cost.")] = 0.10,
    model: Annotated[str, typer.Option(help="Which Claude model to use.")] = DEFAULT_MODEL,
    yes: Annotated[bool, typer.Option("--yes", help="Do not ask before sending the code change to the AI.")] = False,
    report: Annotated[Path | None, typer.Option("--report", help="Also write an HTML report to this file.")] = None,
) -> None:
    """Let the AI read a code change and test both versions with its own requests."""
    check_local_url(old_url)
    check_local_url(new_url)
    ignored = frozenset(ignore or [])

    try:
        diff_text = diff_file.read_text(encoding="utf-8")
    except OSError as error:
        typer.secho(f"Could not read {diff_file}: {error.strerror}", fg="red", err=True)
        raise typer.Exit(code=2)

    saved_requests = load_requests_or_exit(requests_file) if requests_file is not None else []

    if not os.environ.get("ANTHROPIC_API_KEY"):
        typer.secho("ANTHROPIC_API_KEY is not set. Export your own key first.", fg="red", err=True)
        raise typer.Exit(code=2)

    if not yes:
        typer.echo(f"This sends the code change in {diff_file} ({len(diff_text)} characters) to Anthropic ({model}),")
        typer.echo("together with the answers from both versions. Passwords, keys and tokens are hidden first.")
        if not typer.confirm("Send it?"):
            typer.echo("Nothing was sent.")
            raise typer.Exit(code=2)

    budget = AgentBudget(AgentLimits(max_requests=max_requests, max_cost_usd=max_cost))

    with (
        httpx.Client(base_url=old_url, timeout=timeout) as old_client,
        httpx.Client(base_url=new_url, timeout=timeout) as new_client,
    ):
        saved_results = [compare_one(request, old_client, new_client, ignored) for request in saved_requests]
        toolbox = AgentToolbox(
            diff_text=diff_text,
            run_request=lambda request: compare_one(request, old_client, new_client, ignored),
            budget=budget,
            saved_results=saved_results,
        )
        try:
            outcome = run_agent(ClaudeClient(model), toolbox, budget)
        except AIError as error:
            typer.secho(str(error), fg="red", err=True)
            raise typer.Exit(code=2)

    print_report(outcome.results)
    print_agent_summary(outcome)
    if report is not None:
        save_report_or_exit(report, outcome.results, outcome)

    if any(result.outcome != "same" for result in outcome.results):
        raise typer.Exit(code=1)

def print_agent_summary(outcome: AgentOutcome) -> None:
    typer.echo()
    typer.secho(f"Agent stopped: {outcome.stopped_because}", bold=True)
    typer.echo(f"Requests sent: {len(outcome.results)}, AI calls: {outcome.ai_calls}, cost: about ${outcome.cost_usd:.4f}")
    if outcome.finish_report is not None:
        typer.echo(f"AI's summary: {outcome.finish_report.summary}")
        typer.secho(f"AI's guess at the cause: {outcome.finish_report.likely_cause}", fg="cyan")

def load_requests_or_exit(path: Path) -> list[TestRequest]:
    try:
        return load_requests(path)
    except RequestFileError as error:
        typer.secho(str(error), fg="red", err=True)
        raise typer.Exit(code=2)

def save_report_or_exit(path: Path, results: list[RequestResult], agent_outcome: AgentOutcome | None = None) -> None:
    try:
        write_report(build_report(results, agent_outcome), path)
    except (OSError, ReportTemplateError) as error:
        typer.secho(f"Could not write the report to {path}: {error}", fg="red", err=True)
        raise typer.Exit(code=2)
    typer.echo(f"Report written to {path}")

def compare_one(
    request: TestRequest, old_client: httpx.Client, new_client: httpx.Client, ignore: frozenset[str]
) -> RequestResult:
    old = send_request(old_client, request)
    new = send_request(new_client, request)
    return RequestResult(request=request, old=old, new=new, differences=compare_responses(old, new, ignore))

def check_local_url(url: str) -> None:
    if httpx.URL(url).host not in LOCAL_HOSTS:
        raise typer.BadParameter(f"{url} is not on this computer. SideBySide only sends requests to localhost.")