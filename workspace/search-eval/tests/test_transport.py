import unittest
from seval import transport
from seval.arms import ARMS
from tests.fakes import ENV, fixture_bytes


def seq(*responses):
    it = iter(responses)
    calls = []

    def send(req, timeout=30):
        calls.append(req)
        return next(it)
    send.calls = calls
    return send


OK = fixture_bytes("tavily")


class RetryTest(unittest.TestCase):
    def setUp(self):
        self.sleeps = []
        self.arm = ARMS["tavily"]

    def run_(self, send):
        return transport.call_with_retry(self.arm, "q", ENV, send=send, sleep=self.sleeps.append)

    def test_500_then_ok(self):
        res, attempts, lat, raw, hdrs = self.run_(seq((500, b"boom", {}, None), (OK[0], OK[1], {}, None)))
        self.assertEqual((res.status, attempts), ("ok", 2))
        self.assertEqual(self.sleeps, [2])
        self.assertEqual(raw, OK[1])

    def test_429_retry_after_capped(self):
        res, attempts, *_ = self.run_(seq((429, b"slow", {"retry-after": "30"}, None), (OK[0], OK[1], {}, None)))
        self.assertEqual((res.status, attempts), ("ok", 2))
        self.assertEqual(self.sleeps, [10])

    def test_429_retry_after_small(self):
        self.run_(seq((429, b"slow", {"Retry-After": "3"}, None), (OK[0], OK[1], {}, None)))
        self.assertEqual(self.sleeps, [3])

    def test_two_timeouts(self):
        res, attempts, *_ = self.run_(seq((None, b"", {}, "timeout"), (None, b"", {}, "timeout")))
        self.assertEqual((res.status, attempts), ("timeout", 2))
        self.assertIsNone(res.http_status)

    def test_conn_error_then_500(self):
        res, attempts, *_ = self.run_(seq((None, b"", {}, "conn: refused"), (502, b"bad gw", {}, None)))
        self.assertEqual((res.status, attempts, res.http_status), ("http_error", 2, 502))

    def test_auth_no_retry(self):
        send = seq((401, b"no", {}, None))
        res, attempts, *_ = self.run_(send)
        self.assertEqual((res.status, attempts), ("auth", 1))
        self.assertEqual(self.sleeps, [])

    def test_400_no_retry(self):
        res, attempts, *_ = self.run_(seq((400, b"bad", {}, None)))
        self.assertEqual((res.status, attempts), ("http_error", 1))

    def test_build_error_is_recorded(self):
        res, attempts, *_ = transport.call_with_retry(self.arm, "q", {}, send=seq(), sleep=self.sleeps.append)
        self.assertEqual((res.status, attempts), ("http_error", 0))
        self.assertIn("TAVILY_API_KEY", res.error)
