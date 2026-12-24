#!/usr/bin/env python3
"""One time: let the meetings page see when Diego is busy and create its own calendar.

    python3 tools/google_calendar.py ~/Descargas/client_secret_....json

The file is an OAuth client of type "Desktop app". Google opens in the browser; the result goes to
~/.config/diegoatencia/google.json, readable only by you. Withdraw it at https://myaccount.google.com/connections
"""
import base64
import hashlib
import http.server
import json
import os
import secrets
import sys
import urllib.parse
import urllib.request
import webbrowser

SCOPES = "https://www.googleapis.com/auth/calendar.freebusy https://www.googleapis.com/auth/calendar.app.created"
OUT = os.path.expanduser("~/.config/diegoatencia/google.json")


def post(url, data, headers=None):
    with urllib.request.urlopen(urllib.request.Request(url, data, headers or {}), timeout=20) as resp:
        return json.loads(resp.read())


def main():
    client = json.load(open(sys.argv[1]))["installed"]
    state, verifier, got = secrets.token_urlsafe(24), secrets.token_urlsafe(64), {}

    class Back(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.path).query))
            if q.get("state") == state:
                got.update(q)
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"Done. You can close this tab.")

        def log_message(self, *args):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Back)
    back = f"http://127.0.0.1:{server.server_port}"
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
        "client_id": client["client_id"], "redirect_uri": back, "response_type": "code", "scope": SCOPES, "state": state,
        "code_challenge": challenge, "code_challenge_method": "S256", "access_type": "offline", "prompt": "consent"})
    print("If the browser does not open, go to:\n" + url)
    webbrowser.open(url)
    while not got:
        server.handle_request()
    if "code" not in got:
        sys.exit("Google said: " + got.get("error", "no code"))
    token = post("https://oauth2.googleapis.com/token", urllib.parse.urlencode({
        "code": got["code"], "client_id": client["client_id"], "client_secret": client["client_secret"],
        "redirect_uri": back, "grant_type": "authorization_code", "code_verifier": verifier}).encode())
    if set(SCOPES.split()) - set(token["scope"].split()):
        sys.exit("Both permissions are needed: tick the two boxes on Google's page and run this again.")
    calendar = post("https://www.googleapis.com/calendar/v3/calendars",
                    json.dumps({"summary": "Meetings from diegoatencia.dev", "timeZone": "Europe/Madrid"}).encode(),
                    {"Authorization": "Bearer " + token["access_token"], "Content-Type": "application/json"})
    os.makedirs(os.path.dirname(OUT), mode=0o700, exist_ok=True)
    with open(os.open(OUT, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as fh:
        json.dump({"client_id": client["client_id"], "client_secret": client["client_secret"],
                   "refresh_token": token["refresh_token"], "calendar": calendar["id"]}, fh)
    print("Saved", OUT)


main()
