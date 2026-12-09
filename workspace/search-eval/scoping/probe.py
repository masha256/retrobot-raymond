"""One-request probe per provider (RET-284 scoping). Never prints secrets."""
import json, os, sys, time, urllib.request, urllib.error, pathlib, subprocess

ENV = pathlib.Path.home() / ".hermes/profiles/raymond/.env"
OUT = pathlib.Path(__file__).parent / "probes"
OUT.mkdir(exist_ok=True)


def env():
    d = {}
    for line in ENV.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[7:]
        k, v = line.split("=", 1)
        v = v.strip().strip('"').strip("'")
        if v:
            d[k] = v
    return d


E = env()
Q = "Chainlink S&P Global DataLink"


def call(name, url, body=None, headers=None, method=None):
    h = {"content-type": "application/json", "user-agent": "ret284-probe/0.1"}
    h.update(headers or {})
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=h, method=method or ("POST" if data else "GET"))
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read(); status = r.status; rh = dict(r.headers)
    except urllib.error.HTTPError as e:
        raw = e.read(); status = e.code; rh = dict(e.headers)
    ms = int((time.time() - t) * 1000)
    try:
        js = json.loads(raw)
    except Exception:
        js = {"_raw": raw[:2000].decode("utf-8", "replace")}
    (OUT / f"{name}.json").write_text(json.dumps({"status": status, "ms": ms, "headers": {k: v for k, v in rh.items() if 'ratelimit' in k.lower() or 'cost' in k.lower() or 'credit' in k.lower()}, "body": js}, indent=1))
    return status, ms, js


def summarize(name, status, ms, results, chars):
    print(f"{name:22s} status={status} ms={ms} results={results} chars={chars}")


which = sys.argv[1:] or ["parallel_fast", "parallel_adv", "exa", "tavily", "brave", "anthropic"]

if "parallel_fast" in which or "parallel_adv" in which:
    for mode in ("fast", "advanced"):
        if f"parallel_{mode[:3] if mode=='advanced' else mode}" not in which:
            continue
        s, ms, js = call(f"parallel_{mode}", "https://api.parallel.ai/v1/search",
                         {"objective": f"Latest news about {Q}", "search_queries": [Q], "mode": mode,
                          "advanced_settings": {"max_results": 10}},
                         {"x-api-key": E["PARALLEL_API_KEY"]})
        res = js.get("results", []) if isinstance(js, dict) else []
        summarize(f"parallel_{mode}", s, ms, len(res), sum(len("".join(r.get("excerpts") or [])) for r in res))

if "exa" in which:
    s, ms, js = call("exa", "https://api.exa.ai/search",
                     {"query": Q, "numResults": 10, "type": "auto", "contents": {"highlights": True, "text": {"maxCharacters": 3000}}},
                     {"x-api-key": E["EXA_API_KEY"]})
    res = js.get("results", []) if isinstance(js, dict) else []
    summarize("exa", s, ms, len(res), sum(len(r.get("text") or "") for r in res))
    print("  exa costDollars:", js.get("costDollars") if isinstance(js, dict) else None)

if "tavily" in which:
    s, ms, js = call("tavily", "https://api.tavily.com/search",
                     {"query": Q, "max_results": 10, "search_depth": "advanced", "topic": "news", "include_raw_content": False},
                     {"authorization": f"Bearer {E['TAVILY_API_KEY']}"})
    res = js.get("results", []) if isinstance(js, dict) else []
    summarize("tavily", s, ms, len(res), sum(len(r.get("content") or "") for r in res))

if "brave" in which:
    import urllib.parse
    s, ms, js = call("brave", "https://api.search.brave.com/res/v1/web/search?" + urllib.parse.urlencode({"q": Q, "count": 10, "extra_snippets": "true"}),
                     None, {"x-subscription-token": E["BRAVE_SEARCH_API_KEY"], "accept": "application/json"})
    res = (js.get("web") or {}).get("results", []) if isinstance(js, dict) else []
    summarize("brave", s, ms, len(res), sum(len(r.get("description") or "") + len(" ".join(r.get("extra_snippets") or [])) for r in res))

if "anthropic" in which:
    import anthropic
    ver = subprocess.run(["npm", "view", "@anthropic-ai/claude-code", "version"], capture_output=True, text=True).stdout.strip() or "2.1.0"
    tok = E["CLAUDE_CODE_OAUTH_TOKEN"]
    c = anthropic.Anthropic(auth_token=tok, api_key=None, base_url="https://api.anthropic.com",
                            default_headers={"anthropic-beta": "claude-code-20250219,oauth-2025-04-20",
                                             "user-agent": f"claude-code/{ver} (external, cli)", "x-app": "cli"})
    t = time.time()
    m = c.messages.create(model="claude-haiku-4-5", max_tokens=600,
                          system=[{"type": "text", "text": "You are Claude Code, Anthropic's official CLI for Claude."},
                                  {"type": "text", "text": "Run exactly one web search with the user's query verbatim, then reply OK."}],
                          tools=[{"type": "web_search_20250305", "name": "web_search", "max_uses": 1}],
                          messages=[{"role": "user", "content": Q}])
    ms = int((time.time() - t) * 1000)
    d = m.model_dump()
    (OUT / "anthropic.json").write_text(json.dumps({"status": 200, "ms": ms, "body": d}, indent=1, default=str))
    res = [b for blk in d["content"] if blk["type"] == "web_search_tool_result" for b in (blk["content"] if isinstance(blk["content"], list) else [])]
    summarize("anthropic(haiku)", 200, ms, len(res), sum(len(r.get("encrypted_content") or "") for r in res))
    print("  usage:", d["usage"])
    print("  keys of a result:", list(res[0].keys()) if res else None)
