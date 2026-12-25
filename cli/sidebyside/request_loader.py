import json
from pathlib import Path

from pydantic import ValidationError

from sidebyside.models import TestRequest


class RequestFileError(Exception):
    pass


def load_requests(path: Path) -> list[TestRequest]:
    if not path.exists():
        raise RequestFileError(f"Requests file not found: {path}")

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise RequestFileError(
            f"{path} is not valid JSON (line {error.lineno}): {error.msg}"
        ) from error

    if not isinstance(data, list):
        raise RequestFileError(f"{path} must contain a JSON list of requests")

    loaded: list[TestRequest] = []
    for number, item in enumerate(data, start=1):
        try:
            loaded.append(TestRequest.model_validate(item))
        except ValidationError as error:
            raise RequestFileError(f"Request {number} in {path} is invalid:\n{error}") from error

    return loaded