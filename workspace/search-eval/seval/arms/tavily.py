"""Tavily /search (advanced depth = 2 credits)."""
from . import Request, error_result, hits_result, jbody, load_json, parse_error

URL = "https://api.tavily.com/search"
COST = 0.016


def build_request(query_text: str, env: dict) -> Request:
    return Request("POST", URL, {"authorization": f"Bearer {env['TAVILY_API_KEY']}", "content-type": "application/json"},
                   jbody({"query": query_text, "max_results": 10, "search_depth": "advanced", "topic": "general"}))


def parse(status: int, body: bytes, headers: dict):
    if status >= 400:
        return error_result(status, body)
    d = load_json(body)
    if not isinstance(d, dict) or not isinstance(d.get("results"), list):
        return parse_error(status, body, "no results list")
    rows = [(r.get("url"), r.get("title"), r.get("published_date"), r.get("content") or "")
            for r in d["results"] if isinstance(r, dict)]
    return hits_result(status, rows, COST)
