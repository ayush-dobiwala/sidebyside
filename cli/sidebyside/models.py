from typing import Any, Literal

from pydantic import BaseModel, field_validator

HttpMethod = Literal["GET", "POST", "PUT", "PATCH", "DELETE"]
DifferenceKind = Literal["added", "removed", "changed", "type_changed"]
Outcome = Literal["same", "changed", "crashed"]


class TestRequest(BaseModel):
    __test__ = False

    name: str
    method: HttpMethod
    path: str
    body: Any = None
    
    @field_validator("path")
    @classmethod
    def path_must_be_relative(cls, value: str) -> str:
        if not value.startswith("/") or value.startswith("//"):
            raise ValueError("path must start with a single '/', for example /checkout")
        return value


class CapturedResponse(BaseModel):
    status_code: int | None = None
    body: str = ""
    error: str | None = None


class Difference(BaseModel):
    location: str
    kind: DifferenceKind
    old_value: str | None = None
    new_value: str | None = None


class RequestResult(BaseModel):
    request: TestRequest
    old: CapturedResponse
    new: CapturedResponse
    differences: list[Difference] = []

    @property
    def outcome(self) -> Outcome:
        if self.old.error is not None or self.new.error is not None:
            return "crashed"
        if self.differences:
            return "changed"
        return "same"