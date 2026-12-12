import json, subprocess, unittest
from pathlib import Path
from unittest import mock

from seval import anthropic_client as ac
from seval.arms import ARMS
from seval.arms import anthropic as arm

FX = Path(__file__).parent / "fixtures"
ENV = {"CLAUDE_CODE_OAUTH_TOKEN": "sk-ant-oat-TEST"}


class BuildTest(unittest.TestCase):
    def setUp(self):
        ac._VERSION = "2.1.3"

    def tearDown(self):
        ac._VERSION = None

    def test_body_and_headers(self):
        r = arm.build_request("Bitcoin news", ENV)
        self.assertEqual((r.method, r.url), ("POST", "https://api.anthropic.com/v1/messages"))
        b = json.loads(r.body)
        self.assertEqual(b["model"], "claude-haiku-4-5")
        self.assertEqual(b["max_tokens"], 300)
        self.assertEqual(b["tools"], [{"type": "web_search_20250305", "name": "web_search", "max_uses": 1}])
        self.assertEqual(b["system"][0], {"type": "text", "text": ac.IDENTITY})
        self.assertEqual(ac.IDENTITY, "You are Claude Code, Anthropic's official CLI for Claude.")
        self.assertEqual(b["system"][1]["text"], "Run exactly one web_search with the user's text as the query, verbatim. Then reply OK.")
        self.assertEqual(b["messages"], [{"role": "user", "content": "Bitcoin news"}])
        h = r.headers
        self.assertEqual(h["authorization"], "Bearer sk-ant-oat-TEST")
        self.assertEqual(h["anthropic-beta"], "claude-code-20250219,oauth-2025-04-20")
        self.assertEqual(h["x-app"], "cli")
        self.assertEqual(h["user-agent"], "claude-code/2.1.3 (external, cli)")
        self.assertEqual(h["anthropic-version"], "2023-06-01")
        self.assertNotIn("x-api-key", h)
        self.assertNotIn("sk-ant-oat-TEST", r.body.decode())

    def test_registered(self):
        self.assertIs(ARMS["anthropic"], arm)


class ParseTest(unittest.TestCase):
    def fixture(self):
        d = json.loads((FX / "anthropic.json").read_text())
        return d["body"]

    def test_ok(self):
        b = self.fixture()
        r = arm.parse(200, json.dumps(b).encode(), {})
        results = [x for blk in b["content"] if blk["type"] == "web_search_tool_result" for x in blk["content"]]
        self.assertEqual(r.status, "ok")
        self.assertEqual(r.n_hits, 3)
        self.assertEqual(r.text_chars, 0)
        self.assertEqual(r.input_tokens, b["usage"]["input_tokens"])
        self.assertEqual(r.output_tokens, b["usage"]["output_tokens"])
        self.assertEqual(r.issued_query, "Chainlink S&P Global DataLink")
        self.assertEqual(r.web_search_requests, 1)
        self.assertEqual(r.hits[0].url, results[0]["url"])
        self.assertEqual(r.hits[0].provider_date_raw, results[0]["page_age"])
        self.assertEqual(r.hits[0].snippet, "")
        self.assertEqual(r.cost_usd, 0.0)

    def test_no_search(self):
        b = {"content": [{"type": "text", "text": "OK"}], "usage": {"input_tokens": 50, "output_tokens": 2,
                                                                     "server_tool_use": {"web_search_requests": 0}}}
        r = arm.parse(200, json.dumps(b).encode(), {})
        self.assertEqual(r.status, "no_search")
        self.assertEqual(r.input_tokens, 50)

    def test_search_error_result(self):
        b = {"content": [{"type": "server_tool_use", "input": {"query": "q"}},
                         {"type": "web_search_tool_result", "content": {"type": "web_search_tool_result_error", "error_code": "max_uses_exceeded"}}],
             "usage": {"input_tokens": 50, "output_tokens": 2, "server_tool_use": {"web_search_requests": 1}}}
        r = arm.parse(200, json.dumps(b).encode(), {})
        self.assertEqual(r.status, "http_error")
        self.assertIn("max_uses_exceeded", r.error)

    def test_zero_results(self):
        b = {"content": [{"type": "server_tool_use", "input": {"query": "q"}}, {"type": "web_search_tool_result", "content": []}],
             "usage": {"input_tokens": 50, "output_tokens": 2, "server_tool_use": {"web_search_requests": 1}}}
        self.assertEqual(arm.parse(200, json.dumps(b).encode(), {}).status, "no_results")

    def test_errors(self):
        ident = json.dumps({"type": "error", "error": {"type": "rate_limit_error", "message": "Error"}}).encode()
        self.assertEqual(arm.parse(429, ident, {}).status, "auth")
        real = json.dumps({"type": "error", "error": {"type": "rate_limit_error", "message": "Rate limited"}}).encode()
        self.assertEqual(arm.parse(429, real, {}).status, "rate_limited")
        floor = json.dumps({"error": {"message": "Claude Code 1.0.0 does not support this model; version 2.0 or newer is required"}}).encode()
        self.assertEqual(arm.parse(400, floor, {}).status, "auth")
        self.assertEqual(arm.parse(400, b'{"error":{"message":"bad"}}', {}).status, "http_error")
        self.assertEqual(arm.parse(529, b'overloaded', {}).status, "http_error")
        self.assertEqual(arm.parse(200, b'<html>', {}).status, "parse_error")
        self.assertEqual(arm.parse(200, b'{"content": null}', {}).status, "parse_error")
        self.assertTrue(ac.is_auth_rejection(429, ident))
        self.assertFalse(ac.is_auth_rejection(429, real))


class VersionTest(unittest.TestCase):
    def setUp(self):
        ac._VERSION = None

    def tearDown(self):
        ac._VERSION = None

    def test_newer_wins(self):
        cp = subprocess.CompletedProcess([], 0, stdout="2.0.9 (Claude Code)\n", stderr="")
        with mock.patch.object(ac.subprocess, "run", return_value=cp), \
             mock.patch.object(ac, "_npm_latest", return_value="2.1.3"):
            self.assertEqual(ac.claude_code_version(), "2.1.3")
        ac._VERSION = None
        with mock.patch.object(ac.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, stdout="2.10.0 (Claude Code)", stderr="")), \
             mock.patch.object(ac, "_npm_latest", return_value="2.9.9"):
            self.assertEqual(ac.claude_code_version(), "2.10.0")

    def test_both_fail(self):
        with mock.patch.object(ac.subprocess, "run", side_effect=FileNotFoundError), \
             mock.patch.object(ac, "_npm_latest", return_value=None):
            self.assertEqual(ac.claude_code_version(), ac.PINNED_VERSION)

    def test_cached(self):
        with mock.patch.object(ac.subprocess, "run", side_effect=FileNotFoundError) as r, \
             mock.patch.object(ac, "_npm_latest", return_value="2.2.2"):
            ac.claude_code_version(); ac.claude_code_version()
            self.assertEqual(r.call_count, 1)
