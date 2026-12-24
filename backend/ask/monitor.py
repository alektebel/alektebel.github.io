"""Uptime, measured: every 5 minutes a schedule asks each service something and writes down what happened.

/status publishes it. Percentages are cut, never rounded up: 99.96 shows as 99.9, and 100 means no failure at all.
"""
import time
import urllib.request

import brain
import store

KEEP_DAYS, RECENT = 90, 48
_cache = {"at": 0.0, "value": None}


def _mus():
    with urllib.request.urlopen("https://34.253.36.5.sslip.io/", timeout=8) as resp:
        return resp.status == 200


def _site():
    with urllib.request.urlopen("https://diegoatencia.dev/", timeout=8) as resp:
        return resp.status == 200


CHECKS = {"site": _site, "mus": _mus, "agent": brain.ping}


def run():
    today = time.strftime("%Y-%m-%d", time.gmtime())
    for name, check in CHECKS.items():
        start = time.monotonic()
        try:
            ok = bool(check())
        except Exception as exc:  # any failure is a failed check
            print("check failed:", name, repr(exc))
            ok = False
        ms = round((time.monotonic() - start) * 1000)
        seen = store.get_status(name) or {"days": {}, "recent": []}
        n, good = seen["days"].get(today, [0, 0])
        seen["days"][today] = [n + 1, good + ok]
        seen["days"] = dict(sorted(seen["days"].items())[-KEEP_DAYS:])
        seen["recent"] = (seen["recent"] + [ms if ok else None])[-RECENT:]
        store.put_status(name, seen)
    _cache["at"] = 0.0


def percent(good, n):
    return 100.0 if n and good == n else (good * 1000 // n) / 10 if n else None


def nines(good, n):
    """How many nines the checks prove: 3 means 99.9%. With no failures yet, n checks can prove only so many."""
    count = 0
    while max(n - good, 1) * 10 ** (count + 1) <= n:
        count += 1
    return count


def _median(recent):
    ok = sorted(ms for ms in recent if ms is not None)
    return ok[len(ok) // 2] if ok else None


def summary():
    if time.monotonic() - _cache["at"] < 30 and _cache["value"]:
        return _cache["value"]
    services, total, fine, since = {}, 0, 0, None
    for name in CHECKS:
        seen = store.get_status(name) or {"days": {}, "recent": []}
        n = sum(d[0] for d in seen["days"].values())
        good = sum(d[1] for d in seen["days"].values())
        total, fine = total + n, fine + good
        since = min([x for x in (since, *list(seen["days"])[:1]) if x], default=None)
        services[name] = {"checks": n, "uptime": percent(good, n), "nines": nines(good, n),
                          "median_ms": _median(seen["recent"]), "recent_ms": seen["recent"]}
    value = {"goal": 99.9, "uptime": percent(fine, total), "nines": nines(fine, total), "checks": total, "failed": total - fine, "since": since,
             "window_days": KEEP_DAYS, "services": services}
    _cache.update(at=time.monotonic(), value=value)
    return value
