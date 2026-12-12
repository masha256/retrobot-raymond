"""Exa /search."""
from . import Request, error_result, hits_result, jbody, load_json, parse_error

URL = "https://api.exa.ai/search"
FALLBACK_COST = 0.007


def build_request(query_text: str, env: dict) -> Request:
    return Request("POST", URL, {"x-api-key": env["EXA_API_KEY"], "content-type": "application/json"},
                   jbody({"query": query_text, "numResults": 10, "type": "auto",
                          "contents": {"text": {"maxCharacters": 3000}}}))


def parse(status: int, body: bytes, headers: dict):
    if status >= 400:
        return error_result(status, body)
    d = load_json(body)
    if not isinstance(d, dict) or not isinstance(d.get("results"), list):
        return parse_error(status, body, "no results list")
    cost = (d.get("costDollars") or {}).get("total")
    cost = float(cost) if isinstance(cost, (int, float)) else FALLBACK_COST
    rows = [(r.get("url"), r.get("title"), r.get("publishedDate"), r.get("text") or "")
            for r in d["results"] if isinstance(r, dict)]
    return hits_result(status, rows, cost)
