"""Anthropic server web_search via haiku on the subscription token (spec 5.1)."""
import json

from ..store import CallResult, Hit
from . import error_result, load_json, parse_error

MODEL = "claude-haiku-4-5"
INSTRUCTION = "Run exactly one web_search with the user's text as the query, verbatim. Then reply OK."


def build_request(query_text: str, env: dict):
    from .. import anthropic_client as ac
    return ac.messages_request(env["CLAUDE_CODE_OAUTH_TOKEN"], {
        "model": MODEL,
        "max_tokens": 300,
        "system": [{"type": "text", "text": ac.IDENTITY}, {"type": "text", "text": INSTRUCTION}],
        "tools": [{"type": "web_search_20250305", "name": "web_search", "max_uses": 1}],
        "messages": [{"role": "user", "content": query_text}],
    })


def parse(status: int, body: bytes, headers: dict) -> CallResult:
    from .. import anthropic_client as ac
    if status >= 400:
        r = error_result(status, body)
        if ac.is_auth_rejection(status, body):
            r.status = "auth"
        return r
    d = load_json(body)
    if not isinstance(d, dict) or not isinstance(d.get("content"), list):
        return parse_error(status, body, "no content list")
    usage = d.get("usage") or {}
    inp, out = usage.get("input_tokens"), usage.get("output_tokens")
    wsr = (usage.get("server_tool_use") or {}).get("web_search_requests")
    issued = next((b.get("input", {}).get("query") for b in d["content"]
                   if isinstance(b, dict) and b.get("type") == "server_tool_use"), None)
    blocks = [b for b in d["content"] if isinstance(b, dict) and b.get("type") == "web_search_tool_result"]
    if not blocks:
        return CallResult("no_search", status, 0, [], 0, inp, out, 0.0, issued, None, wsr or 0)
    hits = []
    for b in blocks:
        c = b.get("content")
        if isinstance(c, dict):  # web_search_tool_result_error
            return CallResult("http_error", status, 0, [], 0, inp, out, 0.0, issued,
                              f"search error: {c.get('error_code')}", wsr)
        for r in c or []:
            if isinstance(r, dict) and r.get("url"):
                hits.append(Hit(len(hits) + 1, r["url"], r.get("title") or "", r.get("page_age"), ""))
    return CallResult("ok" if hits else "no_results", status, len(hits), hits, 0, inp, out, 0.0, issued, None, wsr)
