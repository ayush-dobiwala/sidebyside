import json
from decimal import Decimal
from typing import Any

from sidebyside.models import CapturedResponse, Difference

NOT_JSON = object()


def compare_responses( old: CapturedResponse, new: CapturedResponse, ignore: frozenset[str] = frozenset()) -> list[Difference]:
    differences: list[Difference] = []

    if old.status_code != new.status_code:
        differences.append(
            Difference(
                location="status_code",
                kind="changed",
                old_value=str(old.status_code),
                new_value=str(new.status_code),
            )
        )

    old_json = parse_json(old.body)
    new_json = parse_json(new.body)

    if old_json is NOT_JSON or new_json is NOT_JSON:
        if old.body != new.body:
            differences.append(
                Difference(
                    location="body",
                    kind="changed",
                    old_value=old.body,
                    new_value=new.body,
                )
            )
    else:
        differences.extend(compare_values(remove_fields(old_json, ignore), remove_fields(new_json, ignore), ""))

    return differences


def parse_json(text: str) -> Any:
    try:
        return json.loads(text, parse_float=Decimal)
    except json.JSONDecodeError:
        return NOT_JSON
    

def remove_fields(value: Any, names: frozenset[str]) -> Any:
    if isinstance(value, dict):
        return {key: remove_fields(item, names) for key, item in value.items() if key not in names}
    if isinstance(value, list):
        return [remove_fields(item, names) for item in value]
    return value


def compare_values(old: Any, new: Any, location: str) -> list[Difference]:
    place = location or "body"

    if json_type(old) != json_type(new):
        return [
            Difference(
                location=place,
                kind="type_changed",
                old_value=f"{json_type(old)} {to_text(old)}",
                new_value=f"{json_type(new)} {to_text(new)}",
            )
        ]
    if isinstance(old, dict):
        return compare_objects(old, new, location)
    if isinstance(old, list):
        return compare_lists(old, new, location)
    if old != new:
        return [
            Difference(
                location=place,
                kind="changed",
                old_value=to_text(old),
                new_value=to_text(new),
            )
        ]
    return []


def compare_objects(
    old: dict[str, Any], new: dict[str, Any], location: str
) -> list[Difference]:
    differences: list[Difference] = []

    for key in old:
        child = f"{location}.{key}" if location else key
        if key not in new:
            differences.append(
                Difference(location=child, kind="removed", old_value=to_text(old[key]))
            )
        else:
            differences.extend(compare_values(old[key], new[key], child))

    for key in new:
        if key not in old:
            child = f"{location}.{key}" if location else key
            differences.append(
                Difference(location=child, kind="added", new_value=to_text(new[key]))
            )

    return differences


def compare_lists(old: list[Any], new: list[Any], location: str) -> list[Difference]:
    differences: list[Difference] = []

    for index in range(max(len(old), len(new))):
        child = f"{location}[{index}]"
        if index >= len(new):
            differences.append(
                Difference(
                    location=child, kind="removed", old_value=to_text(old[index])
                )
            )
        elif index >= len(old):
            differences.append(
                Difference(location=child, kind="added", new_value=to_text(new[index]))
            )
        else:
            differences.extend(compare_values(old[index], new[index], child))

    return differences


def json_type(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, Decimal)):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    return "object"


def to_text(value: Any) -> str:
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, dict):
        return (
            "{"
            + ", ".join(
                f"{json.dumps(key)}: {to_text(item)}" for key, item in value.items()
            )
            + "}"
        )
    if isinstance(value, list):
        return "[" + ", ".join(to_text(item) for item in value) + "]"
    return json.dumps(value)
