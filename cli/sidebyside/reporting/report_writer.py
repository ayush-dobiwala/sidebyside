from importlib.resources import files
from pathlib import Path

from sidebyside.reporting.json_report import Report, report_to_json

TEMPLATE_NAME = "report_template.html"
PLACEHOLDER = "__SIDEBYSIDE_REPORT_DATA__"
SLOT_START = '<script id="report-data" type="application/json">'
SLOT_END = "</script>"
EMPTY_SLOT = f"{SLOT_START}{PLACEHOLDER}{SLOT_END}"


class ReportTemplateError(Exception):
    pass


def load_template() -> str:
    return files("sidebyside.reporting").joinpath(TEMPLATE_NAME).read_text(encoding="utf-8")


def make_safe_for_script(json_text: str) -> str:
    return json_text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def fill_template(template: str, report: Report) -> str:
    if template.count(EMPTY_SLOT) != 1:
        raise ReportTemplateError("The report page must have exactly one empty report-data slot.")
    data = make_safe_for_script(report_to_json(report))
    return template.replace(EMPTY_SLOT, f"{SLOT_START}{data}{SLOT_END}")


def write_report(report: Report, path: Path) -> None:
    path.write_text(fill_template(load_template(), report), encoding="utf-8")