"""Meeting requests: free slots, a request, and Diego's yes or no.

  GET  /meetings                                   free slots
  POST /meetings  {"start", "name", "email", "topic"}   hold a slot and tell Diego
  GET/POST /meetings/review?slot=&key=             Diego's private link: accept or decline

Nothing reaches a calendar until Diego accepts. Google access is two narrow scopes: free/busy (no names, no guests)
and a calendar this app created. The language model has no part in this and never sees the credentials.
Without Google access it stays closed, so nobody can book over a time it could not check.
"""
import datetime as dt
import hmac
import html
import json
import os
import re
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request

import brain
import store

DAYS, FIRST, LAST, MINUTES = (1, 2, 3), 17, 19, 30      # Tuesday to Thursday, 17:00 to 19:00 in Madrid
NOTICE, AHEAD, HOLD, MAX_PENDING = 24 * 3600, 21, 3 * 86400, 8
UTC = dt.timezone.utc
_EMAIL = re.compile(r"[^@\s<>\",;:]{1,64}@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+")
_token = {"value": "", "until": 0.0}
_busy = {"at": 0.0, "value": None}


def ready():
    """Whether meetings can be offered at all. Until then they are not mentioned anywhere."""
    return os.environ.get("MEET_DEMO") == "1" or bool(brain.secret().get("google"))


class Closed(Exception):
    """Meetings cannot be offered right now."""


class Invalid(Exception):
    """Something the person asking can fix."""


def _offset(day):
    """Madrid's UTC offset on an evening. Summer time runs from the last Sunday of March to the last of October."""
    def last_sunday(month):
        end = dt.date(day.year, month, 31)
        return end - dt.timedelta(days=(end.weekday() + 1) % 7)
    return 2 if last_sunday(3) <= day < last_sunday(10) else 1


def _iso(moment):
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse(text):
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00"))


def local(start):
    moment = _parse(start)
    moment = moment.astimezone(dt.timezone(dt.timedelta(hours=_offset(moment.date()))))
    return f"{moment:%A} {moment.day} {moment:%B}, {moment:%H:%M} in Madrid"


def _all(now):
    today = dt.datetime.fromtimestamp(now, UTC).date()
    for n in range(AHEAD + 1):
        day = today + dt.timedelta(days=n)
        if day.weekday() not in DAYS:
            continue
        zone = dt.timezone(dt.timedelta(hours=_offset(day)))
        for minute in range(FIRST * 60, LAST * 60, MINUTES):
            start = dt.datetime(day.year, day.month, day.day, minute // 60, minute % 60, tzinfo=zone)
            if start.timestamp() >= now + NOTICE:
                yield start


def _google(path, body, token=None):
    url = "https://oauth2.googleapis.com/token" if path == "token" else "https://www.googleapis.com/calendar/v3/" + path
    data = urllib.parse.urlencode(body).encode() if path == "token" else json.dumps(body).encode()
    kind = "application/x-www-form-urlencoded" if path == "token" else "application/json"
    req = urllib.request.Request(url, data, {"Content-Type": kind, **({"Authorization": "Bearer " + token} if token else {})})
    with urllib.request.urlopen(req, timeout=8) as resp:
        return json.loads(resp.read())


def _access():
    creds = brain.secret().get("google")
    if not creds:
        raise Closed("no Google access")
    if time.time() > _token["until"]:
        out = _google("token", {"grant_type": "refresh_token", **{k: creds[k] for k in ("client_id", "client_secret", "refresh_token")}})
        _token.update(value=out["access_token"], until=time.time() + out.get("expires_in", 3600) - 120)
    return creds["calendar"], _token["value"]


def _taken(now, fresh=False):
    """When Diego is busy, as (start, end) pairs."""
    if os.environ.get("MEET_DEMO") == "1":      # local design work, no calendar
        return []
    if not fresh and _busy["value"] is not None and time.time() - _busy["at"] < 60:
        return _busy["value"]
    try:
        calendar, token = _access()
        out = _google("freeBusy", {"timeMin": _iso(dt.datetime.fromtimestamp(now, UTC)),
                                   "timeMax": _iso(dt.datetime.fromtimestamp(now + (AHEAD + 2) * 86400, UTC)),
                                   "items": [{"id": "primary"}, {"id": calendar}]}, token)
        found = []
        for name in ("primary", calendar):
            entry = out["calendars"][name]
            if entry.get("errors"):
                raise Closed(str(entry["errors"]))
            found += [(_parse(b["start"]), _parse(b["end"])) for b in entry.get("busy", [])]
    except (OSError, KeyError, ValueError) as exc:
        raise Closed(repr(exc)) from exc
    _busy.update(at=time.time(), value=found)
    return found


def free(fresh=False):
    now = time.time()
    taken, length = _taken(now, fresh), dt.timedelta(minutes=MINUTES)
    slots = [s for s in _all(now) if not any(a < s + length and s < b for a, b in taken)]
    held = store.slots([_iso(s) for s in slots])
    pending = sum(1 for h in held.values() if h["state"] == "pending")
    return [_iso(s) for s in slots if _iso(s) not in held], pending


def listing():
    slots, pending = free()
    return {"minutes": MINUTES, "timezone": "Europe/Madrid", "slots": [{"start": s, "madrid": local(s)} for s in slots] if pending < MAX_PENDING else [],
            "how": "Diego accepts or declines each request personally. If accepted, a Google Calendar invitation with a video link arrives by email."}


def _line(value, limit):
    return " ".join(str(value or "").split())[:limit]


def request(payload, base):
    start, name, topic = _line(payload.get("start"), 30), _line(payload.get("name"), 80), _line(payload.get("topic"), 500)
    email = _line(payload.get("email"), 200)
    if not name or not topic:
        raise Invalid("name and topic are required: who is it for, and what about?")
    if not _EMAIL.fullmatch(email):
        raise Invalid("email must be a valid address: the invitation is sent there.")
    slots, pending = free(fresh=True)
    if pending >= MAX_PENDING:
        raise Invalid("There are already many requests waiting for Diego. Please try again in a few days.")
    if start not in slots:
        raise Invalid("That time is not free. Get the current list and use one of its start values.")
    key, now = secrets.token_urlsafe(24), int(time.time())
    held = {"state": "pending", "key": key, "name": name, "email": email, "topic": topic}
    if not store.hold(start, held, min(now + HOLD, int(_parse(start).timestamp()))):
        raise Invalid("Somebody just asked for that time. Pick another one.")
    link = f"{base}/meetings/review?" + urllib.parse.urlencode({"slot": start, "key": key})
    try:
        _notify(f"Meeting request: {local(start)}", f"{name} ({email}) asks for {MINUTES} minutes on {local(start)}.\n\n"
                f"About: {topic}\n\nAccept or decline:\n{link}\n\nThe time is held for you until then, 3 days at most.")
    except Exception:
        store.release(start)
        raise
    return {"state": "waiting for Diego", "start": start, "madrid": local(start), "minutes": MINUTES,
            "message": f"Asked for {local(start)}. It is not confirmed yet: if Diego accepts, a calendar invitation arrives by email."}


def _notify(subject, text):
    topic = os.environ.get("NOTIFY_TOPIC", "")
    if not topic:
        if os.environ.get("MEET_DEMO") == "1":
            print(subject + "\n" + text, flush=True)
            return
        raise Closed("nowhere to tell Diego")
    import boto3
    boto3.client("sns").publish(TopicArn=topic, Subject=subject[:99], Message=text)


def _invite(start, held):
    if os.environ.get("MEET_DEMO") == "1":
        return
    calendar, token = _access()
    end = _iso(_parse(start) + dt.timedelta(minutes=MINUTES))
    # The id comes from the request, so pressing Accept twice cannot make two events.
    event = {"id": "m" + held["key"].encode().hex(), "summary": f"{held['name']} and Diego", "description": held["topic"],
             "start": {"dateTime": start}, "end": {"dateTime": end}, "attendees": [{"email": held["email"], "displayName": held["name"]}],
             "conferenceData": {"createRequest": {"requestId": held["key"], "conferenceSolutionKey": {"type": "hangoutsMeet"}}}}
    try:
        _google(f"calendars/{urllib.parse.quote(calendar, safe='')}/events?conferenceDataVersion=1&sendUpdates=all", event, token)
    except urllib.error.HTTPError as exc:
        if exc.code != 409:      # 409: it is already there
            raise


PAGE = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>Meeting request</title><style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#f7f1e1;color:#13224a;font:18px/1.5 system-ui,sans-serif}
main{width:min(520px,calc(100vw - 40px))}h1{font-size:30px;line-height:1.15;margin:0 0 18px}p{margin:0 0 12px;overflow-wrap:anywhere}form{display:flex;gap:10px;margin-top:26px}
button{min-height:48px;padding:0 24px;border:1px solid #13224a;border-radius:24px;background:none;color:#13224a;font:500 17px system-ui,sans-serif;cursor:pointer}button.yes{background:#13224a;color:#fff}</style><main>%s</main></html>"""


def review(method, slot, key, choice):
    """Opening the link changes nothing, so a mail scanner that follows it cannot accept a meeting. Returns (status, html)."""
    held = store.slots([slot]).get(slot) if slot else None
    if not held or not hmac.compare_digest(held["key"].encode(), key.encode()):
        return 404, PAGE % "<h1>Nothing to review here</h1><p>The request was declined, has expired, or the link is incomplete.</p>"
    e = {k: html.escape(v) for k, v in held.items()}
    when = html.escape(local(slot))
    if method == "POST" and choice == "accept" and held["state"] == "pending":
        _invite(slot, held)
        store.settle(slot, {**held, "state": "accepted"}, int(_parse(slot).timestamp()) + 86400)
        return 200, PAGE % f"<h1>Accepted</h1><p>{when}. The invitation is on its way to {e['email']}.</p>"
    if method == "POST" and choice == "decline" and held["state"] == "pending":
        store.release(slot)
        return 200, PAGE % f"<h1>Declined</h1><p>The time is free again. {e['name']} has not been told; you can write to {e['email']}.</p>"
    if held["state"] == "accepted":
        return 200, PAGE % f"<h1>Already accepted</h1><p>{when}, with {e['name']} ({e['email']}).</p>"
    return 200, PAGE % (f"<h1>{when}</h1><p><b>{e['name']}</b> ({e['email']}), {MINUTES} minutes</p><p>{e['topic']}</p>"
                        '<form method="post"><button class="yes" name="choice" value="accept">Accept and invite</button>'
                        '<button name="choice" value="decline">Decline</button></form>')
