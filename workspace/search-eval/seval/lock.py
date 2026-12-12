"""Single-process lock (spec 11)."""
import fcntl
import time
from contextlib import contextmanager
from pathlib import Path

from .config import ROOT


class Locked(Exception):
    pass


@contextmanager
def hold(path: Path | None = None, wait_s: float = 600):
    path = Path(path or ROOT / "data/.lock")
    path.parent.mkdir(parents=True, exist_ok=True)
    f = open(path, "w")
    deadline = time.monotonic() + wait_s
    try:
        while True:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise Locked(str(path))
                time.sleep(0.05)
        yield
    finally:
        try:
            fcntl.flock(f, fcntl.LOCK_UN)
        finally:
            f.close()
