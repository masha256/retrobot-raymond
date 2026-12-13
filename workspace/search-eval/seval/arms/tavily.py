"""Tavily /search (advanced depth = 2 credits). topic=news from the 2026-12-13 19:30 PT sweep (Mike); before that
topic=general. Calls are tagged with VARIANT so the scorecard can compare the two periods."""
from . import Request, error_result, hits_result, jbody, load_json, parse_error

URL = "https://api.tavily.com/search"
COST = 0.016
VARIANT = "topic=news"


def build_request(query_text: str, env: dict) -> Request:
    return Request("POST", URL, {"authorization": f"Bearer {env['TAVILY_API_KEY']}", "content-type": "application/json"},
                   jbody({"query": query_text, "max_results": 10, "search_depth": "advanced", "topic": "news"}))


def parse(status: int, body: bytes, headers: dict):
    if status >= 400:
        return error_result(status, body)
    d = load_json(body)
    if not isinstance(d, dict) or not isinstance(d.get("results"), list):
        return parse_error(status, body, "no results list")
    rows = [(r.get("url"), r.get("title"), r.get("published_date"), r.get("content") or "")
            for r in d["results"] if isinstance(r, dict)]
    return hits_result(status, rows, COST)
