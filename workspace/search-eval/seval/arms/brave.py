"""Brave web search."""
from urllib.parse import urlencode

from . import Request, error_result, hits_result, load_json, parse_error, strip_tags

URL = "https://api.search.brave.com/res/v1/web/search"
COST = 0.005


def build_request(query_text: str, env: dict) -> Request:
    return Request("GET", URL + "?" + urlencode({"q": query_text, "count": 10, "extra_snippets": "true"}),
                   {"x-subscription-token": env["BRAVE_SEARCH_API_KEY"], "accept": "application/json"}, None)


def parse(status: int, body: bytes, headers: dict):
    if status == 422 and b"SUBSCRIPTION_TOKEN_INVALID" in body:
        status_res = error_result(401, body)
        status_res.http_status = 422
        return status_res
    if status >= 400:
        return error_result(status, body)
    d = load_json(body)
    if not isinstance(d, dict) or "error" in d:
        return parse_error(status, body, "unexpected body")
    if "web" not in d:
        return hits_result(status, [], COST) if d.get("type") == "search" else parse_error(status, body, "no web")
    web = d["web"]
    if not isinstance(web, dict) or not isinstance(web.get("results"), list):
        return parse_error(status, body, "no web.results list")
    rows = []
    for r in web["results"]:
        if not isinstance(r, dict):
            continue
        text = strip_tags(r.get("description")) + "".join("\n" + strip_tags(s) for s in (r.get("extra_snippets") or []))
        rows.append((r.get("url"), strip_tags(r.get("title")), r.get("page_age"), text))
    return hits_result(status, rows, COST)
