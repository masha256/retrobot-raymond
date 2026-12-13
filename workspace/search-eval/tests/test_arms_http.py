import json, re, unittest
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

from seval.arms import ARMS, parallel, exa, tavily, brave

FX = Path(__file__).parent / "fixtures"
ENV = {"PARALLEL_API_KEY": "PKEY-123", "EXA_API_KEY": "EKEY-456", "TAVILY_API_KEY": "TKEY-789",
       "BRAVE_SEARCH_API_KEY": "BKEY-000", "CLAUDE_CODE_OAUTH_TOKEN": "sk-ant-oat-TEST"}


def fx(name):
    d = json.loads((FX / f"{name}.json").read_text())
    body = d["body"]
    return d["status"], (body if isinstance(body, str) else json.dumps(body)).encode(), d.get("headers", {})


def strip_tags(s):
    return re.sub(r"<[^>]+>", "", s or "")


class RegistryTest(unittest.TestCase):
    def test_names(self):
        self.assertEqual(set(ARMS), {"parallel_fast", "parallel_advanced", "exa", "tavily", "brave", "anthropic"})


class BuildTest(unittest.TestCase):
    def body(self, r):
        return json.loads(r.body)

    def test_parallel(self):
        for arm, mode in ((parallel.FAST, "fast"), (parallel.ADVANCED, "advanced")):
            r = arm.build_request("q", ENV)
            self.assertEqual((r.method, r.url), ("POST", "https://api.parallel.ai/v1/search"))
            self.assertEqual(r.headers["x-api-key"], "PKEY-123")
            b = self.body(r)
            self.assertEqual(b, {"objective": "Find recent news, announcements and filings relevant to: q",
                                 "search_queries": ["q"], "mode": mode, "advanced_settings": {"max_results": 10}})

    def test_exa(self):
        r = exa.build_request("q", ENV)
        self.assertEqual((r.method, r.url), ("POST", "https://api.exa.ai/search"))
        self.assertEqual(r.headers["x-api-key"], "EKEY-456")
        self.assertEqual(self.body(r), {"query": "q", "numResults": 10, "type": "auto",
                                        "contents": {"text": {"maxCharacters": 3000}}})

    def test_tavily(self):
        r = tavily.build_request("q", ENV)
        self.assertEqual((r.method, r.url), ("POST", "https://api.tavily.com/search"))
        self.assertEqual(r.headers["authorization"], "Bearer TKEY-789")
        self.assertEqual(self.body(r), {"query": "q", "max_results": 10, "search_depth": "advanced", "topic": "news"})
        self.assertEqual(tavily.VARIANT, "topic=news")  # Mike 2026-12-13: switched from general, from the 19:30 PT sweep

    def test_brave(self):
        r = brave.build_request("q x", ENV)
        self.assertEqual(r.method, "GET")
        u = urlsplit(r.url)
        self.assertEqual(u.netloc + u.path, "api.search.brave.com/res/v1/web/search")
        self.assertEqual(parse_qs(u.query), {"q": ["q x"], "count": ["10"], "extra_snippets": ["true"]})
        self.assertEqual(r.headers["x-subscription-token"], "BKEY-000")
        self.assertIsNone(r.body)

    def test_key_only_in_headers(self):
        for name in ("parallel_fast", "parallel_advanced", "exa", "tavily", "brave"):
            r = ARMS[name].build_request("q", ENV)
            blob = r.url + (r.body or b"").decode()
            for v in ENV.values():
                self.assertNotIn(v, blob, name)


class ParseTest(unittest.TestCase):
    def check(self, arm, fixture, list_of, text_of, date_key, cost):
        st, body, h = fx(fixture)
        res = arm.parse(st, body, h)
        rows = list_of(json.loads(body))
        self.assertEqual(res.status, "ok")
        self.assertEqual(res.http_status, 200)
        self.assertEqual(res.n_hits, 3)
        self.assertEqual(len(res.hits), 3)
        self.assertEqual(res.hits[0].url, rows[0]["url"])
        self.assertEqual(res.hits[0].rank, 1)
        self.assertEqual(res.hits[0].provider_date_raw, rows[0].get(date_key))
        self.assertEqual(res.text_chars, sum(len(text_of(r)) for r in rows))
        self.assertTrue(all(len(x.snippet) <= 600 for x in res.hits))
        self.assertEqual(res.hits[0].snippet, text_of(rows[0])[:600])
        self.assertAlmostEqual(res.cost_usd, cost)
        return res

    def test_parallel(self):
        t = lambda r: "\n".join(r.get("excerpts") or [])
        self.check(parallel.FAST, "parallel_fast", lambda b: b["results"], t, "publish_date", 0.001)
        self.check(parallel.ADVANCED, "parallel_advanced", lambda b: b["results"], t, "publish_date", 0.005)

    def test_exa(self):
        st, body, h = fx("exa")
        cost = json.loads(body)["costDollars"]["total"]
        self.check(exa, "exa", lambda b: b["results"], lambda r: r.get("text") or "", "publishedDate", cost)

    def test_exa_cost_fallback(self):
        b = json.loads(fx("exa")[1]); b.pop("costDollars")
        self.assertAlmostEqual(exa.parse(200, json.dumps(b).encode(), {}).cost_usd, 0.007)

    def test_tavily(self):
        self.check(tavily, "tavily", lambda b: b["results"], lambda r: r.get("content") or "", "published_date", 0.016)

    def test_brave(self):
        t = lambda r: strip_tags(r.get("description")) + "".join("\n" + strip_tags(s) for s in (r.get("extra_snippets") or []))
        self.check(brave, "brave", lambda b: b["web"]["results"], t, "page_age", 0.005)

    def test_auth_fixtures(self):
        for name, mod in (("parallel", parallel.FAST), ("exa", exa), ("tavily", tavily), ("brave", brave)):
            st, body, h = fx(f"{name}_auth")
            r = mod.parse(st, body, h)
            self.assertEqual(r.status, "auth", name)
            self.assertEqual(r.http_status, st)
            self.assertEqual(r.hits, [])
            self.assertTrue(r.error)

    def test_errors(self):
        for name in ("parallel_fast", "parallel_advanced", "exa", "tavily", "brave"):
            m = ARMS[name]
            self.assertEqual(m.parse(200, b'{"error":"x"}', {}).status, "parse_error", name)
            self.assertEqual(m.parse(200, b"<html>oops</html>", {}).status, "parse_error", name)
            self.assertEqual(m.parse(200, b'{"results": null, "web": null}', {}).status, "parse_error", name)
            r = m.parse(500, b"x" * 1000, {})
            self.assertEqual((r.status, len(r.error)), ("http_error", 300), name)
            self.assertEqual(m.parse(429, b"slow", {}).status, "rate_limited", name)
            self.assertEqual(m.parse(402, b"pay", {}).status, "auth", name)
            self.assertEqual(m.parse(403, b"no", {}).status, "auth", name)

    def test_no_results_and_empty_url(self):
        self.assertEqual(parallel.FAST.parse(200, b'{"results": []}', {}).status, "no_results")
        self.assertEqual(exa.parse(200, b'{"results": []}', {}).status, "no_results")
        self.assertEqual(tavily.parse(200, b'{"results": []}', {}).status, "no_results")
        self.assertEqual(brave.parse(200, b'{"web": {"results": []}}', {}).status, "no_results")
        self.assertEqual(brave.parse(200, b'{"type": "search"}', {}).status, "no_results")
        r = tavily.parse(200, json.dumps({"results": [{"url": "", "content": "a"}, {"url": "https://a.com", "content": "bb"}]}).encode(), {})
        self.assertEqual((r.n_hits, r.hits[0].rank, r.hits[0].url, r.text_chars), (1, 1, "https://a.com", 2))
