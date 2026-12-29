from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

CONFIG_FILE_NAME = "sidebyside.yml"


class AISettings(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    max_requests: int = Field(default=20, alias="maxRequests", ge=1)


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    build: str | None = None
    start: str
    port_variable: str = Field(alias="portVariable")
    health_check: str = Field(default="/", alias="healthCheck")
    requests: Path | None = None
    ignore: list[str] = []
    ai: AISettings = AISettings()

    @field_validator("health_check")
    @classmethod
    def health_check_must_be_a_path(cls, value: str) -> str:
        if not value.startswith("/") or value.startswith("//"):
            raise ValueError("healthCheck must start with a single '/', for example /health")
        return value


class SettingsError(Exception):
    pass


def load_settings(path: Path) -> Settings:
    if not path.exists():
        raise SettingsError(f"{path} not found. Run 'sidebyside init' to create one.")

    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise SettingsError(f"{path} is not valid YAML:\n{error}") from error

    if not isinstance(data, dict):
        raise SettingsError(f"{path} must contain settings such as 'start: ...'")

    try:
        settings = Settings.model_validate(data)
    except ValidationError as error:
        raise SettingsError(f"{path} has a problem:\n{error}") from error

    if settings.requests is not None:
        settings = settings.model_copy(update={"requests": path.parent / settings.requests})
    return settings