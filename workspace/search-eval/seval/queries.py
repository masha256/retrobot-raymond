"""Fixed Pluto-style query set (spec 6)."""
import json
from dataclasses import dataclass
from datetime import datetime

from .config import PT, ROOT

TEMPLATES = {
    "crypto": {
        "news": "{name} crypto news {month}",
        "ann": "{name} announcement governance upgrade",
        "reg": "{name} exchange listing delisting regulatory",
    },
    "equity": {
        "news": "{name} stock news {month}",
        "ann": "{name} announcement product earnings guidance",
        "reg": "{name} SEC filing analyst price target",
    },
}


@dataclass(frozen=True)
class Query:
    id: str
    symbol: str
    template: str
    text: str


def load_markets() -> list[dict]:
    return json.loads((ROOT / "markets.json").read_text())


def load_seeds() -> list[dict]:
    return json.loads((ROOT / "seeds.json").read_text())


def build(kind: str, now: datetime, markets: list[dict], seeds: list[dict]) -> list[Query]:
    if kind not in ("full", "news"):
        raise ValueError(kind)
    month = now.astimezone(PT).strftime("%B %Y")
    templates = ("news", "ann", "reg") if kind == "full" else ("news",)
    out = []
    for t in templates:
        for m in markets:
            text = TEMPLATES[m["class"]][t].format(name=m["name"], month=month)
            out.append(Query(f"{m['symbol']}:{t}", m["symbol"], t, text))
    if kind == "full":
        out += [Query(f"seed:{s['id']}", s["symbol"], "seed", s["query"]) for s in seeds]
    return out
