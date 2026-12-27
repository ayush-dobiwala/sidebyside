from pathlib import Path
from typing import Annotated

import httpx
import typer

from sidebyside.comparator import compare_responses
from sidebyside.console_report import print_report
from sidebyside.models import RequestResult, TestRequest
from sidebyside.request_loader import RequestFileError, load_requests
from sidebyside.request_sender import send_request

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}

app = typer.Typer()


@app.callback()
def sidebyside() -> None:
    """Compare how two versions of a web app answer the same requests."""


@app.command()
def compare(
    requests_file: Annotated[Path, typer.Option("--requests", help="JSON file with the requests to send.")],
    old_url: Annotated[str, typer.Option(help="Where the old version is running.")] = "http://localhost:8081",
    new_url: Annotated[str, typer.Option(help="Where the new version is running.")] = "http://localhost:8082",
    timeout: Annotated[float, typer.Option(help="Seconds to wait for each answer.")] = 10.0,
    ignore: Annotated[list[str] | None, typer.Option(help="A field name to ignore, at any depth. Repeat it for more.")] = None,
) -> None:
    """Send every request to both versions and print what changed."""
    check_local_url(old_url)
    check_local_url(new_url)
    ignored = frozenset(ignore or [])

    try:
        requests = load_requests(requests_file)
    except RequestFileError as error:
        typer.secho(str(error), fg="red", err=True)
        raise typer.Exit(code=2)

    with (
        httpx.Client(base_url=old_url, timeout=timeout) as old_client,
        httpx.Client(base_url=new_url, timeout=timeout) as new_client,
    ):
        results = [compare_one(request, old_client, new_client, ignored) for request in requests]
    
    print_report(results)

    if any(result.outcome != "same" for result in results):
        raise typer.Exit(code=1)

def compare_one(
    request: TestRequest, old_client: httpx.Client, new_client: httpx.Client, ignore: frozenset[str]
) -> RequestResult:
    old = send_request(old_client, request)
    new = send_request(new_client, request)
    return RequestResult(request=request, old=old, new=new, differences=compare_responses(old, new, ignore))

def check_local_url(url: str) -> None:
    if httpx.URL(url).host not in LOCAL_HOSTS:
        raise typer.BadParameter(f"{url} is not on this computer. SideBySide only sends requests to localhost.")