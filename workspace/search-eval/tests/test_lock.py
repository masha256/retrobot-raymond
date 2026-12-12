import tempfile, threading, time, unittest
from pathlib import Path
from seval import lock


class LockTest(unittest.TestCase):
    def test_lock(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / ".lock"
            with lock.hold(p, wait_s=0.2):
                with self.assertRaises(lock.Locked):
                    with lock.hold(p, wait_s=0.2):
                        pass
            with lock.hold(p, wait_s=0.2):
                pass

    def test_waits_then_acquires(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / ".lock"
            got = []

            def holder():
                with lock.hold(p, wait_s=1):
                    time.sleep(0.4)
            t = threading.Thread(target=holder); t.start(); time.sleep(0.1)
            with lock.hold(p, wait_s=3):
                got.append(1)
            t.join()
            self.assertEqual(got, [1])
