"""systemd --user timers (spec 4)."""
import subprocess
import sys
from pathlib import Path

UNIT_DIR = Path.home() / ".config/systemd/user"
TZ = "America/Los_Angeles"
TIMERS = ("seval-full.timer", "seval-news.timer", "seval-judge.timer", "seval-quota.timer")
SCHEDULE = {"full": ["07:30"], "news": ["01:30", "13:30", "19:30"], "judge": ["08:30"], "quota": ["*:00", "*:30"]}


def _service(root: Path, python: str, name: str, cmd: str, post: str | None = None, timeout: str = "3h") -> str:
    log = f"{root}/logs/{name}-$$(date -u +%%Y%%m%%dT%%H%%M%%SZ).log"
    text = (f"[Unit]\nDescription=search-eval {name} (RET-284)\n\n[Service]\nType=oneshot\nWorkingDirectory={root}\n"
            f"Environment=PYTHONUNBUFFERED=1\nTimeoutStartSec={timeout}\n"
            f"ExecStart=/bin/sh -c 'mkdir -p {root}/logs; ({cmd}) >> {log} 2>&1'\n")
    if post:  # ExecStopPost runs even when ExecStart failed or hit TimeoutStartSec
        text += f"ExecStopPost=/bin/sh -c '({post}) >> {root}/logs/{name}-report-$$(date -u +%%Y%%m%%dT%%H%%M%%SZ).log 2>&1'\n"
    return text


def _timer(name: str, times: list[str]) -> str:
    cal = "".join(f"OnCalendar=*-*-* {t}:00 {TZ}\n" for t in times)
    return (f"[Unit]\nDescription=search-eval {name} timer (RET-284)\n\n[Timer]\n{cal}"
            f"Persistent=false\nAccuracySec=1s\nUnit=seval-{name}.service\n\n[Install]\nWantedBy=timers.target\n")


def units(root: Path, python: str) -> dict[str, str]:
    py = f"{python} -m seval"
    cmds = {"full": f"{py} sweep --kind full", "news": f"{py} sweep --kind news", "judge": f"{py} judge", "quota": f"{py} quota"}
    out = {}
    for name, cmd in cmds.items():
        if name == "judge":
            out[f"seval-{name}.service"] = _service(root, python, name, cmd, post=f"{py} report", timeout="5h")
        elif name == "quota":
            out[f"seval-{name}.service"] = _service(root, python, name, cmd, timeout="2min")
        else:
            out[f"seval-{name}.service"] = _service(root, python, name, cmd)
        out[f"seval-{name}.timer"] = _timer(name, SCHEDULE[name])
    return out


def run_systemctl(args: list[str]):
    subprocess.run(["systemctl", "--user", *args], check=True)


def install(root: Path, python: str = "/usr/bin/python3", unit_dir: Path = UNIT_DIR, systemctl=run_systemctl):
    unit_dir = Path(unit_dir)
    unit_dir.mkdir(parents=True, exist_ok=True)
    for fn, text in units(Path(root), python).items():
        (unit_dir / fn).write_text(text)
    systemctl(["daemon-reload"])
    systemctl(["enable", "--now", *TIMERS])


def remove(unit_dir: Path = UNIT_DIR, systemctl=run_systemctl):
    unit_dir = Path(unit_dir)
    systemctl(["disable", "--now", *TIMERS])
    for name in ("full", "news", "judge", "quota"):
        for ext in ("service", "timer"):
            (unit_dir / f"seval-{name}.{ext}").unlink(missing_ok=True)
    systemctl(["daemon-reload"])
