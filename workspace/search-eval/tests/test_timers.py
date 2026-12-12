import tempfile, unittest
from pathlib import Path

from seval import timers

ROOT = Path("/srv/se")


class TimersTest(unittest.TestCase):
    def test_units(self):
        u = timers.units(ROOT, "/usr/bin/python3")
        self.assertEqual(set(u), {"seval-full.service", "seval-full.timer", "seval-news.service", "seval-news.timer",
                                  "seval-judge.service", "seval-judge.timer", "seval-quota.service", "seval-quota.timer"})
        news = u["seval-news.timer"]
        cal = [l for l in news.splitlines() if l.startswith("OnCalendar=")]
        self.assertEqual(cal, ["OnCalendar=*-*-* 01:30:00 America/Los_Angeles", "OnCalendar=*-*-* 13:30:00 America/Los_Angeles",
                               "OnCalendar=*-*-* 19:30:00 America/Los_Angeles"])
        self.assertIn("OnCalendar=*-*-* 07:30:00 America/Los_Angeles", u["seval-full.timer"])
        self.assertIn("OnCalendar=*-*-* 08:30:00 America/Los_Angeles", u["seval-judge.timer"])
        for k, v in u.items():
            if k.endswith(".timer"):
                self.assertIn("Persistent=false", v)
                self.assertIn("AccuracySec=1s", v)
                self.assertIn("WantedBy=timers.target", v)
            else:
                self.assertIn("WorkingDirectory=/srv/se", v)
                self.assertIn("Type=oneshot", v)
                self.assertIn("/usr/bin/python3 -m seval", v)
                self.assertIn("/srv/se/logs/", v)
        self.assertIn("-m seval sweep --kind full", u["seval-full.service"])
        self.assertIn("-m seval sweep --kind news", u["seval-news.service"])
        j = u["seval-judge.service"]
        self.assertIn("-m seval judge", j)
        self.assertIn("-m seval report", j)
        self.assertLess(j.index("seval judge"), j.index("seval report"))
        self.assertRegex(j, r"ExecStart=.*\(/usr/bin/python3 -m seval judge\) >> .*/logs/judge-")
        self.assertRegex(j, r"ExecStopPost=.*\(/usr/bin/python3 -m seval report\) >> .*/logs/judge-report-")
        self.assertIn("%%Y", j)  # systemd escapes % in ExecStart

    def test_install_remove(self):
        with tempfile.TemporaryDirectory() as d:
            calls = []
            ud = Path(d) / "user"
            timers.install(ROOT, python="/usr/bin/python3", unit_dir=ud, systemctl=calls.append)
            self.assertEqual(len(list(ud.iterdir())), 8)
            self.assertEqual(calls, [["daemon-reload"], ["enable", "--now", "seval-full.timer", "seval-news.timer", "seval-judge.timer", "seval-quota.timer"]])
            calls.clear()
            timers.remove(unit_dir=ud, systemctl=calls.append)
            self.assertEqual(list(ud.iterdir()), [])
            self.assertEqual(calls, [["disable", "--now", "seval-full.timer", "seval-news.timer", "seval-judge.timer", "seval-quota.timer"], ["daemon-reload"]])


class DefaultPythonTest(unittest.TestCase):
    def test_system_python_default(self):
        with tempfile.TemporaryDirectory() as d:
            timers.install(ROOT, unit_dir=Path(d), systemctl=lambda a: None)
            self.assertIn("ExecStart=/bin/sh -c 'mkdir -p /srv/se/logs; (/usr/bin/python3 -m seval sweep --kind full)",
                          (Path(d) / "seval-full.service").read_text())
