"""Probe vendor web tools. Run with the Hermes venv python.

  web_tools_probe.py loop [question]   client-side web_search/web_fetch via Parallel on the OAuth token
  web_tools_probe.py list <mcp url>    raw MCP tools/list (names, args, required)

Reads ~/.hermes/profiles/raymond/.env itself; prints no secrets.
"""
import json, os, re, sys, time, urllib.request


def load_env(path='~/.hermes/profiles/raymond/.env'):
    env = {}
    for line in open(os.path.expanduser(path)):
        m = re.match(r'^\s*(?:export\s+)?([A-Z_]+)=(.*)$', line.strip())
        if m:
            env[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    return env


def rpc(url, method, params, sid=None, rid=1):
    h = {'content-type': 'application/json', 'accept': 'application/json, text/event-stream'}
    if sid:
        h['mcp-session-id'] = sid
    body = {'jsonrpc': '2.0', 'method': method, 'params': params}
    if rid is not None:
        body['id'] = rid
    with urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode(), h), timeout=20) as r:
        sid = r.headers.get('mcp-session-id') or sid
        txt = r.read().decode()
    if 'data:' in txt[:80]:
        txt = [l[5:].strip() for l in txt.splitlines() if l.startswith('data:')][-1]
    return (json.loads(txt) if txt.strip() else {}), sid


def mcp_list(url):
    _, sid = rpc(url, 'initialize', {'protocolVersion': '2025-06-18', 'capabilities': {},
                                     'clientInfo': {'name': 'probe', 'version': '0'}})
    try:
        rpc(url, 'notifications/initialized', {}, sid, rid=None)
    except Exception:
        pass
    res, _ = rpc(url, 'tools/list', {}, sid, rid=2)
    for t in res['result']['tools']:
        s = t.get('inputSchema', {})
        print(t['name'], sorted(s.get('properties', {})), 'required', sorted(s.get('required', [])))


def npm_latest():
    try:
        with urllib.request.urlopen('https://registry.npmjs.org/@anthropic-ai/claude-code/latest', timeout=5) as r:
            return json.load(r)['version']
    except Exception:
        return '2.1.333'


def loop(question):
    import anthropic, parallel
    env = load_env()
    tok = env.get('CLAUDE_CODE_OAUTH_TOKEN', '')
    assert tok.startswith('sk-ant-oat'), 'no oauth token'
    client = anthropic.Anthropic(auth_token=tok, api_key=None, base_url='https://api.anthropic.com', default_headers={
        'anthropic-beta': 'claude-code-20250219,oauth-2025-04-20',
        'user-agent': f'claude-code/{npm_latest()} (external, cli)', 'x-app': 'cli'})
    par = parallel.Parallel(api_key=env['PARALLEL_API_KEY'])
    tools = [
        {'name': 'web_search', 'description': 'Search the web. Returns url, title, excerpt per hit.',
         'input_schema': {'type': 'object', 'additionalProperties': False, 'required': ['query'],
                          'properties': {'query': {'type': 'string'}}}},
        {'name': 'web_fetch', 'description': 'Fetch the readable text of one page by URL.',
         'input_schema': {'type': 'object', 'additionalProperties': False, 'required': ['url'],
                          'properties': {'url': {'type': 'string'}}}},
    ]
    retrieved, usage = set(), {'requests': 0, 'input': 0, 'cache_read': 0, 'cache_write': 0, 'output': 0}

    def run_tool(name, inp):
        t = time.time()
        try:
            if name == 'web_search':
                r = par.beta.search(search_queries=[inp['query']], objective=inp['query'], max_results=8)
                out = [{'url': h.url, 'title': h.title, 'excerpt': ' '.join(h.excerpts or [])[:1500]} for h in r.results or []]
            else:
                r = par.beta.extract(urls=[inp['url']], full_content=True)
                out = [{'url': d.url, 'title': d.title, 'content': (d.full_content or '')[:20000]} for d in r.results or []]
            retrieved.update(o['url'] for o in out)
            print(f'  {name} {round(time.time() - t, 1)}s {len(out)} results')
            return json.dumps(out), not out
        except Exception as e:
            return f'{type(e).__name__}: {e}'[:500], True

    system = [{'type': 'text', 'text': "You are Claude Code, Anthropic's official CLI for Claude."},
              {'type': 'text', 'text': 'Use web_search, then web_fetch on the best source. Cite the URL.'}]
    messages = [{'role': 'user', 'content': question}]
    for _ in range(8):
        last = messages[-1]
        if isinstance(last['content'], list):
            last['content'][-1]['cache_control'] = {'type': 'ephemeral'}
        resp = client.messages.create(model='claude-opus-5-5', max_tokens=4000, system=system, tools=tools, messages=messages)
        if isinstance(last['content'], list):
            last['content'][-1].pop('cache_control', None)
        u = resp.usage
        usage['requests'] += 1; usage['input'] += u.input_tokens; usage['output'] += u.output_tokens
        usage['cache_read'] += u.cache_read_input_tokens or 0; usage['cache_write'] += u.cache_creation_input_tokens or 0
        messages.append({'role': 'assistant', 'content': [b.model_dump(exclude_none=True) for b in resp.content]})
        if resp.stop_reason != 'tool_use':
            break
        results = []
        for c in (b for b in resp.content if b.type == 'tool_use'):
            content, err = run_tool(c.name, c.input)
            results.append({'type': 'tool_result', 'tool_use_id': c.id, 'content': content, 'is_error': err})
        messages.append({'role': 'user', 'content': results})
    final = ''.join(b.text for b in resp.content if b.type == 'text')
    print('FINAL:', final[:600])
    print('usage:', usage)
    print('cited & retrieved:', [(u, u.rstrip(').,') in retrieved) for u in re.findall(r'https?://\S+', final)])


if __name__ == '__main__':
    if sys.argv[1:2] == ['list']:
        mcp_list(sys.argv[2])
    else:
        loop(' '.join(sys.argv[2:]) or 'Latest news about Hyperliquid (HYPE)? 2 sentences with source URL.')
