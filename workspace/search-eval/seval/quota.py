"""Claude subscription usage watch (Mike, RET-284): Slack-DM Mike when the 5-hour or 7-day utilization reaches 80%,
so he can apply a usage reset. One 1-token haiku call reads the unified rate-limit headers. Alerts once per window
(keyed by its reset time) per threshold step."""
import json
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from pathlib import Path

from . import anthropic_client, config, transport
from .arms import Request
from .arms.anthropic import MODEL

THRESHOLDS = (0.80, 0.90)
MIKE = "<@U0CBKGZFU9E>"
WINDOWS = {"5h": "5-hour", "7d": "7-day"}
PFX = "anthropic-ratelimit-unified-"


def parse(h: dict) -> dict:
    out = {}
    for w in WINDOWS:
        u = h.get(f"{PFX}{w}-utilization")
        if u is None:
            continue
        r = h.get(f"{PFX}{w}-reset")
        out[w] = {"util": float(u), "reset": int(r) if r and r.isdigit() else None}
    out["status"] = h.get(f"{PFX}status")
    return out


def _slack(env, text, send):
    r = Request("POST", "https://slack.com/api/chat.postMessage",
                {"authorization": f"Bearer {env['SLACK_BOT_TOKEN']}", "content-type": "application/json; charset=utf-8"},
                json.dumps({"channel": env.get("SLACK_HOME_CHANNEL", "D0CB723PZK3"), "text": text}).encode())
    st, body, _, err = send(r, timeout=20)
    ok = st == 200 and json.loads(body or b"{}").get("ok")
    if not ok:
        print(f"slack post failed: status={st} err={err} body={body[:200]!r}")
    return bool(ok)


def _when(ts):
    if not ts:
        return "unknown"
    return datetime.fromtimestamp(ts, timezone.utc).astimezone(ZoneInfo("America/Los_Angeles")).strftime("%a %b %d %H:%M PT")


def check(env, state_path: Path | None = None, send=transport.send) -> int:
    state_path = Path(state_path or config.ROOT / "data/quota-alerts.json")
    body = {"model": MODEL, "max_tokens": 1, "messages": [{"role": "user", "content": "ping"}],
            "system": anthropic_client.IDENTITY}
    st, _, h, err = send(anthropic_client.messages_request(env["CLAUDE_CODE_OAUTH_TOKEN"], body), timeout=30)
    u = parse(h or {})
    if not any(w in u for w in WINDOWS):
        print(f"quota: no usage headers (status={st} err={err})")
        return 1
    print("quota: " + " ".join(f"{w}={u[w]['util']:.0%} (resets {_when(u[w]['reset'])})" for w in WINDOWS if w in u)
          + f" status={u['status']}")
    flag = state_path.parent / "quota-test-request"
    if flag.exists():  # one-shot end-to-end test requested by Mike: proves the timer -> Slack path
        text = (f"{MIKE} TEST from the search-eval quota watch (scheduled seval-quota timer). Claude subscription "
                + ", ".join(f"{WINDOWS[w]} {u[w]['util']:.0%} (resets {_when(u[w]['reset'])})" for w in WINDOWS if w in u)
                + ". Real alerts come at 80% and 90%.")
        if _slack(env, text, send):
            flag.unlink()
            print("test alert sent")
    sent = json.loads(state_path.read_text()) if state_path.exists() else {}
    for w, label in WINDOWS.items():
        if w not in u:
            continue
        util, reset = u[w]["util"], u[w]["reset"]
        steps = [t for t in THRESHOLDS if util >= t]
        if not steps:
            continue
        key = f"{w}:{reset}"
        if max(steps) in sent.get(key, []):
            continue
        exhausted = u["status"] == "rejected" or util >= 1.0
        text = (f"{MIKE} Claude subscription {label} usage is at {util:.0%}"
                + (" — exhausted; the search-eval Anthropic arm and judge are blocked" if exhausted else "")
                + f". Window resets {_when(reset)}. Other window: "
                + ", ".join(f"{WINDOWS[o]} {u[o]['util']:.0%}" for o in WINDOWS if o != w and o in u)
                + ". Apply a usage reset if you want RET-284 search-eval to keep running uninterrupted.")
        if _slack(env, text, send):
            sent.setdefault(key, []).extend(steps)
            sent[key] = sorted(set(sent[key]))
            print(f"alerted: {label} {util:.0%}")
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(sent))
    return 0
