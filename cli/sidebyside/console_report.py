from collections import Counter

import typer

from sidebyside.models import Difference, RequestResult

OUTCOME_COLOURS = {"same": "green", "changed": "yellow", "crashed": "red"}


def format_difference(difference: Difference) -> str:
    if difference.kind == "added":
        return f"{difference.location}: added {difference.new_value}"
    if difference.kind == "removed":
        return f"{difference.location}: removed (was {difference.old_value})"
    if difference.kind == "type_changed":
        return f"{difference.location}: type changed {difference.old_value} -> {difference.new_value}"
    return f"{difference.location}: {difference.old_value} -> {difference.new_value}"


def print_result(result: RequestResult) -> None:
    label = result.outcome.upper()
    request = result.request
    typer.secho(f"{label:<8}", fg=OUTCOME_COLOURS[result.outcome], bold=True, nl=False)
    typer.echo(f" {request.name}  ({request.method} {request.path})")

    if result.outcome == "crashed":
        if result.old.error:
            typer.echo(f"         old: {result.old.error}")
        if result.new.error:
            typer.echo(f"         new: {result.new.error}")
    elif result.outcome == "changed":
        for difference in result.differences:
            typer.echo(f"         {format_difference(difference)}")


def print_report(results: list[RequestResult]) -> None:
    for result in results:
        if result.outcome != "same":
            print_result(result)

    totals = Counter(result.outcome for result in results)
    typer.echo("")
    typer.echo(
        f"{len(results)} requests: "
        f"{totals['same']} same, {totals['changed']} changed, {totals['crashed']} crashed"
    )