import unittest
from seval.canon import canon


class CanonTest(unittest.TestCase):
    def test_cases(self):
        self.assertEqual(canon("https://WWW.Example.com/a/?utm_source=x&b=2&a=1#frag"), "https://example.com/a?a=1&b=2")
        self.assertEqual(canon("https://twitter.com/chainlink/status/1"), "https://x.com/chainlink/status/1")
        self.assertEqual(canon("https://www.x.com/chainlink/status/1/"), "https://x.com/chainlink/status/1")
        self.assertEqual(canon("https://m.example.com/"), "https://example.com/")
        self.assertEqual(canon("https://example.com"), "https://example.com/")
        self.assertEqual(canon("https://e.com/p?fbclid=1&gclid=2&mc_cid=3&ref=4&utm_medium=5&q=ok"), "https://e.com/p?q=ok")
        self.assertEqual(canon("HTTP://E.com/Path"), "http://e.com/Path")
        self.assertEqual(canon("  https://e.com/p  "), "https://e.com/p")
