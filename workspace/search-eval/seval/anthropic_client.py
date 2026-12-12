"""Anthropic Messages API on the Claude subscription OAuth token (spec 5.1)."""
import json
import re
import subprocess
import urllib.request

from .arms import Request

BASE_URL = "https://api.anthropic.com"
IDENTITY = "You are Claude Code, Anthropic's official CLI for Claude."
PINNED_VERSION = "2.1.238"
_VERSION: str | None = None


def _vt(v: str) -> tuple:
    return tuple(int(x) for x in v.split("."))


def _npm_latest() -> str | None:
    try:
        with urllib.request.urlopen("https://registry.npmjs.org/@anthropic-ai/claude-code/latest", timeout=5) as r:
            return json.loads(r.read()).get("version")
    except Exception:
        return None


def claude_code_version() -> str:
    global _VERSION
    if _VERSION:
        return _VERSION
    cands = []
    try:
        out = subprocess.run(["claude", "--version"], capture_output=True, text=True, timeout=5).stdout
        m = re.search(r"\d+\.\d+\.\d+", out or "")
        if m:
            cands.append(m.group(0))
    except Exception:
        pass
    npm = _npm_latest()
    if npm and re.fullmatch(r"\d+\.\d+\.\d+", npm):
        cands.append(npm)
    _VERSION = max(cands, key=_vt) if cands else PINNED_VERSION
    return _VERSION


def headers(token: str, version: str) -> dict:
    return {
        "authorization": f"Bearer {token}",
        "anthropic-beta": "claude-code-20250219,oauth-2025-04-20",
        "anthropic-version": "2023-06-01",
        "user-agent": f"claude-code/{version} (external, cli)",
        "x-app": "cli",
        "content-type": "application/json",
    }


def messages_request(token: str, body: dict) -> Request:
    return Request("POST", BASE_URL + "/v1/messages", headers(token, claude_code_version()), json.dumps(body).encode())


def _err_message(body: bytes) -> str | None:
    try:
        d = json.loads(body)
        return (d.get("error") or {}).get("message")
    except Exception:
        return None


def is_auth_rejection(status: int, body: bytes) -> bool:
    msg = _err_message(body)
    if status == 429 and msg == "Error":
        return True
    if status == 400 and msg and "does not support this model" in msg:
        return True
    return status in (401, 403)
