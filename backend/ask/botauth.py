"""Where a request comes from, proved by signature. No model, no guessing, no dependencies.

Web Bot Auth: HTTP Message Signatures (RFC 9421) as profiled by draft-ietf-webbotauth-httpsig-protocol-01.
The agent signs each request; its public keys are at https://<its domain>/.well-known/http-message-signatures-directory.

A signature proves which domain signed, not that it is honest: anybody can sign for a domain they own. Unsigned agents are
answered too; the signature only marks a conversation as verified. For that, the domain must first be on Diego's list (tools/invite.py allow). Only then are its keys fetched, which also means a
stranger cannot make this server open an address of their choice.
Stricter than the draft on purpose: Ed25519 only, ten minutes at most, each signature once, keys only at the well-known path.
"""
import base64
import hashlib
import json
import re
import time
import urllib.parse
import urllib.request

WELL_KNOWN = "/.well-known/http-message-signatures-directory"
WINDOW, SKEW = 600, 30
TEST_KEY = "poqkLGiymh_W0uP6PZFw-dvez3QJT5SolqXBCW38r0U"      # its private half is printed in RFC 9421
ACCEPT = 'sig1=("@authority" "signature-agent";key="sig1");created;expires;keyid;tag="web-bot-auth"'
_HOST = re.compile(r"(?=.{4,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]*[a-z0-9]")
_ITEM = re.compile(r'"([^"\\]*)"((?:;[a-z*][a-z0-9_.*-]*(?:="[^"\\]*")?)*)')
_PARAM = re.compile(r';\s*([a-z*][a-z0-9_.*-]*)=(?:"((?:[^"\\]|\\["\\])*)"|(-?\d{1,15}))')
_cache = {}


class Bad(Exception):
    """Why a signature was not accepted. Safe to show."""


# --- Ed25519 verification, RFC 8032 section 5.1.7 ---
P, L = 2**255 - 19, 2**252 + 27742317777372353535851937790883648493
D = -121665 * pow(121666, -1, P) % P
ROOT = pow(2, (P - 1) // 4, P)


def _point(raw):
    y = int.from_bytes(raw, "little")
    sign, y = y >> 255, y & (1 << 255) - 1
    if y >= P:
        return None
    x2 = (y * y - 1) * pow(D * y * y + 1, -1, P) % P
    x = pow(x2, (P + 3) // 8, P)
    if (x * x - x2) % P:
        x = x * ROOT % P
    if (x * x - x2) % P or (x == 0 and sign):
        return None
    x = P - x if x & 1 != sign else x
    return x, y, 1, x * y % P


def _add(p, q):
    a, b = (p[1] - p[0]) * (q[1] - q[0]) % P, (p[1] + p[0]) * (q[1] + q[0]) % P
    c, d = 2 * p[3] * q[3] * D % P, 2 * p[2] * q[2] % P
    e, f, g, h = b - a, d - c, d + c, b + a
    return e * f % P, g * h % P, f * g % P, e * h % P


def _times(n, p):
    out = (0, 1, 1, 0)
    while n:
        if n & 1:
            out = _add(out, p)
        p, n = _add(p, p), n >> 1
    return out


def _same(p, q):
    return (p[0] * q[2] - q[0] * p[2]) % P == 0 and (p[1] * q[2] - q[1] * p[2]) % P == 0


BASE = _point((4 * pow(5, -1, P) % P).to_bytes(32, "little"))
ZERO = (0, 1, 1, 0)


def ed25519(public, message, signature):
    if len(public) != 32 or len(signature) != 64:
        return False
    a, r, s = _point(public), _point(signature[:32]), int.from_bytes(signature[32:], "little")
    if not a or not r or s >= L or _same(_times(8, a), ZERO):      # a key of small order would accept anything
        return False
    k = int.from_bytes(hashlib.sha512(signature[:32] + public + message).digest(), "little") % L
    return _same(_times(s, BASE), _add(r, _times(k, a)))


# --- the request ---
def _members(header):
    """A structured-field dictionary as {key: raw value}. Commas inside quotes, brackets and byte strings do not count."""
    out, depth, quoted, start = {}, 0, False, 0
    for i, ch in enumerate(header + ","):
        if ch == '"' and header[i - 1:i] != "\\":
            quoted = not quoted
        elif not quoted and ch in "()":
            depth += 1 if ch == "(" else -1
        elif ch == "," and not quoted and not depth:
            key, sep, value = header[start:i].strip().partition("=")
            if not sep or not re.fullmatch(r"[a-z*][a-z0-9_.*-]{0,63}", key) or key in out:
                raise Bad("a signature header could not be read")
            out[key], start = value, i + 1
    return out


def _b64(text):
    try:
        return base64.b64decode(text, validate=True)
    except ValueError:
        raise Bad("a signature header could not be read") from None


def _unb64url(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def thumbprint(jwk):
    text = json.dumps({"crv": jwk["crv"], "kty": jwk["kty"], "x": jwk["x"]}, separators=(",", ":"))
    return base64.urlsafe_b64encode(hashlib.sha256(text.encode()).digest()).decode().rstrip("=")


def parse(headers):
    """The web-bot-auth signature of a request: its label, covered components, parameters, bytes and the agent's URL."""
    inputs, values = _members(headers.get("signature-input", "")), _members(headers.get("signature", ""))
    if len(inputs) > 5:
        raise Bad("too many signatures")
    for label, raw in inputs.items():
        found = re.fullmatch(r"\(([^()]*)\)(.*)", raw, re.S)
        if not found:
            raise Bad("a signature header could not be read")
        params = {m[0]: m[1] or m[2] for m in _PARAM.findall(found[2])}
        if params.get("tag") != "web-bot-auth":
            continue
        items = _ITEM.findall(found[1])
        if " ".join(f'"{n}"{p}' for n, p in items) != found[1] or len(set(items)) != len(items):
            raise Bad("the covered components could not be read")
        value = re.fullmatch(r":([A-Za-z0-9+/=]*):", values.get(label, ""))
        if not value:
            raise Bad("the signature is missing")
        agent = headers.get("signature-agent", "").strip()
        if agent.startswith('"'):                 # the older form, still sent by agents that follow Cloudflare
            wanted = ("signature-agent", "")
        else:
            agent, wanted = _members(agent).get(label, "") if agent else "", ("signature-agent", f';key="{label}"')
        url = re.fullmatch(r'"(https://[^"\\\s]+)"', agent)
        if not url:
            raise Bad("the Signature-Agent header is missing or is not an https address")
        if wanted not in items or not {("@authority", ""), ("@target-uri", "")} & set(items):
            raise Bad("the signature must cover signature-agent and @authority")
        return {"items": items, "params": params, "raw": raw, "agent": agent, "url": url[1], "signature": _b64(value[1])}
    raise Bad("no signature with tag web-bot-auth")


def base(sig, request):
    """The exact text that was signed, RFC 9421 section 2.5."""
    lines = []
    for name, extra in sig["items"]:
        if name == "signature-agent":
            value = sig["agent"]
        elif name.startswith("@"):
            value = None if extra else request["derived"].get(name)
        else:
            value = None if extra else request["headers"].get(name)
        if value is None:
            raise Bad(f"the signature covers {name}, which is not supported here")
        if "\n" in value or "\r" in value:
            raise Bad("a header could not be read")
        lines.append(f'"{name}"{extra}: {value.strip()}')
    return "\n".join([*lines, '"@signature-params": ' + sig["raw"]]).encode()


def domain(url):
    parts = urllib.parse.urlsplit(url)
    host = (parts.hostname or "").lower()
    if parts.netloc.lower() != host or not _HOST.fullmatch(host) or parts.path.rstrip("/") not in ("", WELL_KNOWN):
        raise Bad(f"Signature-Agent must be https://your-domain, with the keys at {WELL_KNOWN}")
    return host


class _Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(host):
    req = urllib.request.Request(f"https://{host}{WELL_KNOWN}", headers={"Accept": "application/http-message-signatures-directory+json"})
    with urllib.request.build_opener(_Stay).open(req, timeout=4) as resp:
        body = resp.read(65537)
    if len(body) > 65536:
        raise ValueError("directory too large")
    return json.loads(body)["keys"][:20]


def _keys(host, now):
    held = _cache.get(host)
    if not held or now - held[0] > 300:
        try:
            held = _cache[host] = (now, fetch(host))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print("key directory:", host, repr(exc))
            raise Bad(f"the keys of {host} could not be read") from exc
    return held[1]


def verify(request, allowed, once, now=None):
    """The proven domain. allowed(host) says whether Diego let it in; once(id, until) is False for a signature seen before."""
    now = time.time() if now is None else now
    sig = parse(request["headers"])
    params = sig["params"]
    try:
        created, expires, keyid = int(params["created"]), int(params["expires"]), params["keyid"]
    except (KeyError, ValueError):
        raise Bad("the signature needs created, expires and keyid") from None
    if params.get("alg", "ed25519") != "ed25519":
        raise Bad("only ed25519 signatures are accepted")
    if created > now + SKEW or expires <= now or expires <= created or now - created > WINDOW:
        raise Bad(f"the signature is expired or too old: sign each request, {WINDOW // 60} minutes at most")
    if keyid == TEST_KEY:
        raise Bad("that is the public test key")
    host = domain(sig["url"])
    if not allowed(host):
        raise Bad(f"{host} is not on Diego's list")
    text = base(sig, request)
    if ("content-digest", "") in sig["items"]:
        sent = _members(request["headers"]["content-digest"]).get("sha-256", "")
        if sent != ":" + base64.b64encode(hashlib.sha256(request["body"]).digest()).decode() + ":":
            raise Bad("Content-Digest does not match the body")
    for jwk in _keys(host, now):
        try:
            if jwk.get("kty") != "OKP" or jwk.get("crv") != "Ed25519" or thumbprint(jwk) != keyid:
                continue
            if float(jwk.get("nbf", 0)) > now + SKEW or float(jwk.get("exp", now + 1)) <= now:
                continue
            good = ed25519(_unb64url(jwk["x"]), text, sig["signature"])
        except (KeyError, ValueError, TypeError, AttributeError):
            continue
        if not good:
            raise Bad("the signature does not match")
        if not once(hashlib.sha256(sig["signature"]).hexdigest(), int(now) + WINDOW + SKEW + 60):
            raise Bad("that signature was used already: sign each request")
        return host
    raise Bad(f"{host} does not publish that key")
