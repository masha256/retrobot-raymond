"""HTTP send + one retry (spec 5)."""
import socket
import time
import urllib.error
import urllib.request

from .store import CallResult

UA = "seval/0.1 (RET-284)"


def send(req, timeout: float = 30):
    """-> (status | None, body, headers, net_error | None)"""
    h = dict(req.headers)
    h.setdefault("user-agent", UA)
    r = urllib.request.Request(req.url, data=req.body, headers=h, method=req.method)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return resp.status, resp.read(), {k.lower(): v for k, v in resp.headers.items()}, None
    except urllib.error.HTTPError as e:
        try:
            body = e.read()
        except Exception:
            body = b""
        return e.code, body, {k.lower(): v for k, v in (e.headers or {}).items()}, None
    except (socket.timeout, TimeoutError):
        return None, b"", {}, "timeout"
    except urllib.error.URLError as e:
        if isinstance(e.reason, (socket.timeout, TimeoutError)):
            return None, b"", {}, "timeout"
        return None, b"", {}, f"conn: {e.reason}"
    except (ConnectionError, OSError) as e:
        return None, b"", {}, f"conn: {e}"
    except Exception as e:  # http.client.IncompleteRead, BadStatusLine, LineTooLong, ...
        return None, b"", {}, f"conn: {type(e).__name__}: {e}"


def _retry_after(headers: dict) -> float:
    for k, v in headers.items():
        if k.lower() == "retry-after":
            try:
                return min(max(float(v), 0.0), 10.0)
            except ValueError:
                return 2.0
    return 2.0


def _net_result(err: str) -> CallResult:
    return CallResult("timeout" if err == "timeout" else "http_error", None, 0, [], 0, None, None, 0.0, None, err)


def call_with_retry(arm_mod, query_text, env, send=send, sleep=time.sleep):
    """-> (CallResult, attempts, latency_ms of last attempt, raw body, raw headers)"""
    try:
        req = arm_mod.build_request(query_text, env)
    except KeyError as e:
        return CallResult("http_error", None, 0, [], 0, None, None, 0.0, None, f"missing env {e.args[0]}"), 0, 0, b"", {}
    except Exception as e:
        return CallResult("http_error", None, 0, [], 0, None, None, 0.0, None, f"build: {type(e).__name__}: {e}"), 0, 0, b"", {}
    attempts = 0
    while True:
        attempts += 1
        t0 = time.monotonic()
        try:
            status, body, headers, err = send(req, timeout=30)
        except Exception as e:  # a send() that raises is a connection failure, never a lost call
            status, body, headers, err = None, b"", {}, f"conn: {type(e).__name__}: {e}"
        latency = int((time.monotonic() - t0) * 1000)
        if err:
            res = _net_result(err)
            retry, wait = True, 2.0
        else:
            try:
                res = arm_mod.parse(status, body, headers)
            except Exception as e:
                res = CallResult("parse_error", status, 0, [], 0, None, None, 0.0, None,
                                 f"{type(e).__name__}: {e} | " + body[:250].decode("utf-8", "replace"))
            retry = res.status == "rate_limited" or (status >= 500 and res.status != "auth")
            wait = _retry_after(headers) if status == 429 else 2.0
        if retry and attempts < 2:
            sleep(wait)
            continue
        return res, attempts, latency, body, headers
