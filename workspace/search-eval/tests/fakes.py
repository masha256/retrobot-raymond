"""Shared fakes for transport/sweep tests."""
import json, threading
from pathlib import Path

FX = Path(__file__).parent / "fixtures"
ENV = {"PARALLEL_API_KEY": "PKEY-SECRET-1", "EXA_API_KEY": "EKEY-SECRET-2", "TAVILY_API_KEY": "TKEY-SECRET-3",
       "BRAVE_SEARCH_API_KEY": "BKEY-SECRET-4", "CLAUDE_CODE_OAUTH_TOKEN": "sk-ant-oat-SECRET-5"}

HOST_FIXTURE = {"api.parallel.ai": None, "api.exa.ai": "exa", "api.tavily.com": "tavily",
                "api.search.brave.com": "brave", "api.anthropic.com": "anthropic"}


def fixture_bytes(name):
    d = json.loads((FX / f"{name}.json").read_text())
    b = d["body"]
    return d["status"], (b if isinstance(b, str) else json.dumps(b)).encode(), d.get("headers", {})


class FakeSend:
    """Routes by host to the recorded fixtures. overrides: {host: callable(req)->(status, body, headers, err)}."""

    def __init__(self, overrides=None):
        self.overrides = overrides or {}
        self.calls = {}
        self.lock = threading.Lock()

    def __call__(self, req, timeout=30):
        host = req.url.split("/")[2]
        with self.lock:
            self.calls[host] = self.calls.get(host, 0) + 1
        if host in self.overrides:
            return self.overrides[host](req)
        name = HOST_FIXTURE[host]
        if name is None:
            name = "parallel_advanced" if b'"advanced"' in req.body else "parallel_fast"
        st, body, h = fixture_bytes(name)
        return st, body, h, None
