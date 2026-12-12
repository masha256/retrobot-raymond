import urllib.request


def _no_network(*a, **k):
    raise RuntimeError("network disabled in tests")


urllib.request.urlopen = _no_network
