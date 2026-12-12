"""URL canonicalisation (spec 7)."""
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

DROP = {"ref", "fbclid", "gclid", "mc_cid"}


def canon(url) -> str:
    try:
        return _canon(url)
    except (ValueError, TypeError, AttributeError):
        return url.strip() if isinstance(url, str) else str(url)


def _canon(url: str) -> str:
    u = urlsplit(url.strip())
    scheme = u.scheme.lower()
    host = (u.hostname or "").lower()
    for p in ("www.", "m."):
        if host.startswith(p):
            host = host[len(p):]
    if host == "twitter.com":
        host = "x.com"
    netloc = host + (f":{u.port}" if u.port else "")
    path = u.path or "/"
    if len(path) > 1:
        path = path.rstrip("/") or "/"
    q = [(k, v) for k, v in parse_qsl(u.query, keep_blank_values=True)
         if k.lower() not in DROP and not k.lower().startswith("utm_")]
    return urlunsplit((scheme, netloc, path, urlencode(sorted(q)), ""))
