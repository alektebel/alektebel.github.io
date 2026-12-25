"""The CV as a PDF, for people who pass a Cloudflare Turnstile check.

The file travels inside the Lambda package and is never in the public repository (backend/ask/cv.pdf is git-ignored).
Closed until both the file and the Turnstile secret exist: /ask-site/config {"turnstile": "..."}, set with tools/turnstile.py.
"""
import base64
import json
import os
import urllib.parse
import urllib.request

import brain

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cv.pdf")
HOSTS = os.environ.get("TURNSTILE_HOSTS", "diegoatencia.dev,www.diegoatencia.dev").split(",")


class Closed(Exception):
    """The download is not set up."""


def _check(secret, token, address):
    form = urllib.parse.urlencode({"secret": secret, "response": token, "remoteip": address}).encode()
    with urllib.request.urlopen("https://challenges.cloudflare.com/turnstile/v0/siteverify", form, timeout=8) as resp:
        return json.loads(resp.read(10_000))


def pdf(token, address):
    """The file in base64, or None if the check was not passed. Turnstile accepts each token once, for five minutes."""
    secret = os.environ.get("TURNSTILE_SECRET") or brain.secret().get("turnstile")
    if not secret or not os.path.exists(FILE):
        raise Closed
    if not isinstance(token, str) or not 0 < len(token) <= 2048:
        return None
    try:
        out = _check(secret, token, address)
    except (OSError, ValueError) as exc:
        raise Closed from exc
    if out.get("success") is not True or out.get("hostname") not in HOSTS:
        print("turnstile refused:", out.get("error-codes"), out.get("hostname"))
        return None
    with open(FILE, "rb") as fh:
        return base64.b64encode(fh.read()).decode()
