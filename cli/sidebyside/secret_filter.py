import re

HIDDEN = "[HIDDEN]"

SECRET_PATTERNS = [
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.DOTALL),
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+"),
]

NAMED_SECRET = re.compile(
    r"(?i)((?<![A-Za-z0-9])(?:password|passwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token|token)\b"
    r"\s*[\"']?\s*[:=]\s*[\"']?)([^\s\"',;]+)"
)

BEARER_TOKEN = re.compile(r"(?i)(\bbearer\s+)[A-Za-z0-9._~+/=-]+")


def hide_secrets(text: str) -> str:
    for pattern in SECRET_PATTERNS:
        text = pattern.sub(HIDDEN, text)
    text = NAMED_SECRET.sub(rf"\g<1>{HIDDEN}", text)
    text = BEARER_TOKEN.sub(rf"\g<1>{HIDDEN}", text)
    return text