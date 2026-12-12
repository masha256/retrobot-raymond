"""Provider date strings -> UTC ISO (spec 7)."""
import re
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

REL = re.compile(r"^\s*(\d+)\s+(minute|hour|day|week|month)s?\s+ago\s*$", re.I)
UNITS = {"minute": 60, "hour": 3600, "day": 86400, "week": 7 * 86400, "month": 30 * 86400}


def _fmt(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_provider_date(raw: str | None, call_ts: datetime) -> str | None:
    if not raw or not isinstance(raw, str):
        return None
    s = raw.strip()
    m = REL.match(s)
    if m:
        return _fmt(call_ts - timedelta(seconds=int(m.group(1)) * UNITS[m.group(2).lower()]))
    try:
        return _fmt(datetime.fromisoformat(s.replace("Z", "+00:00")))
    except ValueError:
        pass
    try:
        return _fmt(parsedate_to_datetime(s))
    except (TypeError, ValueError, IndexError):
        pass
    for f in ("%B %d, %Y", "%b %d, %Y", "%d %B %Y", "%Y/%m/%d"):
        try:
            return _fmt(datetime.strptime(s, f))
        except ValueError:
            pass
    return None
