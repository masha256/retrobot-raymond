"""Run window and paths."""
import json
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
PT = ZoneInfo("America/Los_Angeles")
FULL_TIME = time(7, 30)


@dataclass
class Config:
    start_date: date | None
    days: int = 7
    arms: list[str] = field(default_factory=list)


def load(path: Path | None = None) -> Config:
    d = json.loads((path or ROOT / "config.json").read_text())
    sd = d.get("start_date")
    return Config(start_date=date.fromisoformat(sd) if sd else None, days=int(d.get("days", 7)), arms=list(d.get("arms", [])))


def window(cfg: Config) -> tuple[datetime, datetime] | None:
    if not cfg.start_date:
        return None
    start = datetime.combine(cfg.start_date, FULL_TIME, tzinfo=PT)
    end = datetime.combine(cfg.start_date + timedelta(days=cfg.days), FULL_TIME, tzinfo=PT)
    return start.astimezone(timezone.utc), end.astimezone(timezone.utc)


def in_window(cfg: Config, now: datetime) -> bool:
    w = window(cfg)
    return bool(w) and w[0] <= now < w[1]


def pt_date(ts: datetime) -> str:
    return ts.astimezone(PT).date().isoformat()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def iso(ts: datetime) -> str:
    return ts.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
