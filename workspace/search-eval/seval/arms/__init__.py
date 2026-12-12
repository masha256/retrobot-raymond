"""Arm registry. Each arm: build_request(query_text, env) -> Request; parse(status, body, headers) -> CallResult."""
import json
import re
from dataclasses import dataclass

from ..store import CallResult, Hit


@dataclass
class Request:
    method: str
    url: str
    headers: dict
    body: bytes | None


def jbody(d: dict) -> bytes:
    return json.dumps(d).encode()


def error_result(status: int, body: bytes, cost: float = 0.0) -> CallResult:
    if status in (401, 402, 403):
        st = "auth"
    elif status == 429:
        st = "rate_limited"
    else:
        st = "http_error"
    return CallResult(st, status, 0, [], 0, None, None, cost, None, body[:300].decode("utf-8", "replace"))


def parse_error(status: int, body: bytes, why: str = "") -> CallResult:
    return CallResult("parse_error", status, 0, [], 0, None, None, 0.0, None,
                      ((why + ": ") if why else "") + body[:300].decode("utf-8", "replace"))


def load_json(body: bytes):
    try:
        return json.loads(body)
    except (ValueError, UnicodeDecodeError):
        return None


def hits_result(status: int, rows: list[tuple[str, str, str | None, str]], cost: float) -> CallResult:
    """rows: (url, title, provider_date_raw, counted_text). Empty urls dropped; ranks renumbered."""
    hits, chars = [], 0
    for url, title, date, text in rows:
        if not url:
            continue
        text = text or ""
        chars += len(text)
        hits.append(Hit(len(hits) + 1, url, title or "", date, text[:600]))
    return CallResult("ok" if hits else "no_results", status, len(hits), hits, chars, None, None, cost, None, None)


TAG = re.compile(r"<[^>]+>")


def strip_tags(s: str | None) -> str:
    return TAG.sub("", s or "")


from . import parallel, exa, tavily, brave  # noqa: E402

ARMS = {
    "parallel_fast": parallel.FAST,
    "parallel_advanced": parallel.ADVANCED,
    "exa": exa,
    "tavily": tavily,
    "brave": brave,
}
try:
    from . import anthropic as _anthropic  # noqa: E402
    ARMS["anthropic"] = _anthropic
except ImportError:  # registered in Task 4
    pass
