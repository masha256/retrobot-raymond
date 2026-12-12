"""Parallel /v1/search (fast, advanced)."""
from . import Request, error_result, hits_result, jbody, load_json, parse_error

URL = "https://api.parallel.ai/v1/search"
OBJECTIVE = "Find recent news, announcements and filings relevant to: {q}"


def _text(ex) -> str:
    if isinstance(ex, str):
        return ex
    return "\n".join(x for x in (ex or []) if isinstance(x, str))


class _Parallel:
    def __init__(self, mode: str, cost: float):
        self.mode, self.cost = mode, cost

    def build_request(self, query_text: str, env: dict) -> Request:
        return Request("POST", URL, {"x-api-key": env["PARALLEL_API_KEY"], "content-type": "application/json"},
                       jbody({"objective": OBJECTIVE.format(q=query_text), "search_queries": [query_text],
                              "mode": self.mode, "advanced_settings": {"max_results": 10}}))

    def parse(self, status: int, body: bytes, headers: dict):
        if status >= 400:
            return error_result(status, body)
        d = load_json(body)
        if not isinstance(d, dict) or not isinstance(d.get("results"), list):
            return parse_error(status, body, "no results list")
        rows = [(r.get("url"), r.get("title"), r.get("publish_date"), _text(r.get("excerpts")))
                for r in d["results"] if isinstance(r, dict)]
        return hits_result(status, rows, self.cost)


FAST = _Parallel("fast", 0.001)
ADVANCED = _Parallel("advanced", 0.005)
