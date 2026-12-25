"""diegoatencia.dev backend: the site chat, Diego's agent for other agents, and an MCP server.

  POST /ask   {"question", "history"?}                       the chat sphere on the site
  GET  /talk  ?message=&conversation_id=&code=               agent to agent, plain text, for agents that can only fetch
  POST /talk  {"message", "conversation_id"?}                the same, JSON
  POST /mcp                                                  MCP, see mcp_server.py
  /talk and every MCP tool need proof of who is calling: a Web Bot Auth signature from a domain Diego allows
  (botauth.py), or an access code he gave out (Authorization: Bearer <code>, or code=). Both: tools/invite.py
  GET/POST /meetings                                         free times and meeting requests, see meetings.py
  POST /cv    {"token"}                                      the CV as a PDF, after a captcha, see resume.py
  GET  /health                                               no model call
  GET  /status                                               measured uptime, see monitor.py

AWS Lambda (python3.12) behind an API Gateway HTTP API; no dependencies beyond the runtime.
Run it locally with tools/dev.py.
"""
import base64
import json
import os
import re
import secrets
import urllib.parse

import botauth
import brain
import guard
import knowledge
import letters
import mcp_server
import meetings
import monitor
import resume
import store

ORIGINS = [o.strip() for o in os.environ.get(
    "ALLOWED_ORIGIN", "https://diegoatencia.dev,https://www.diegoatencia.dev,https://alektebel.github.io").split(",") if o.strip()]
PER_HOUR = int(os.environ.get("CALLS_PER_HOUR", "60"))   # model calls per network address
ALL_PER_HOUR = int(os.environ.get("ALL_CALLS_PER_HOUR", "600"))   # model calls by everyone: the model key is shared with other projects
MAX_TURNS = int(os.environ.get("MAX_TURNS", "40"))       # messages from the other agent in one conversation
LOCAL = re.compile(r"^http://(localhost|127\.0\.0\.1)(:\d+)?$")
MEETINGS_PER_HOUR = 3
DOWN = "Diego's agent is not answering right now."


class Refused(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def _limit(event):
    who = event.get("requestContext", {}).get("http", {}).get("sourceIp", "unknown")
    if store.blocked(who):
        raise Refused(403, f"This address is blocked for a day after repeated attacks. If that is a mistake, write to {knowledge.CONTACT}.")
    if not store.hit(who, PER_HOUR):
        raise Refused(429, f"That is more than {PER_HOUR} messages this hour. Try again later, or write to {knowledge.CONTACT}.")
    if not store.hit("everyone", ALL_PER_HOUR):
        raise Refused(429, f"Too many people are asking right now. Try again later, or write to {knowledge.CONTACT}.")


def guest(event, code=""):
    """Who is calling, proved by signature or access code. Without proof nothing is told and no model runs."""
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    if headers.get("signature-input"):
        _limit(event)
        try:
            return botauth.verify(_signed(event, headers), store.welcome, store.once) + " (signed)"
        except botauth.Bad as exc:
            raise Refused(401, f"Signature not accepted: {exc}. " + mcp_server.LOCKED) from exc
    given = headers.get("authorization", "")
    code = given[7:].strip() if given.lower().startswith("bearer ") else str(code or "").strip()
    if not code:
        raise Refused(401, mcp_server.LOCKED)
    _limit(event)
    who = store.guest(code[:100])
    if not who:
        raise Refused(401, "That access code is wrong, expired or revoked. " + mcp_server.LOCKED)
    return who + " (code)"


def _signed(event, headers):
    """The parts of a request that a signature may cover, as the caller sent them."""
    http = event.get("requestContext", {})
    host = (http.get("domainName") or headers.get("host", "")).lower()
    path, query = event.get("rawPath") or "/", event.get("rawQueryString") or ""
    body = event.get("body") or ""
    return {"headers": headers, "body": base64.b64decode(body) if event.get("isBase64Encoded") else body.encode(),
            "derived": {"@authority": host, "@method": http.get("http", {}).get("method", ""), "@path": path, "@scheme": "https",
                        "@query": "?" + query, "@target-uri": f"https://{host}{path}" + ("?" + query if query else "")}}


def _screen(event, text):
    """Plain attacks stop here: no model reads them, and the address gets a strike."""
    if guard.attack(text):
        store.strike(event.get("requestContext", {}).get("http", {}).get("sourceIp", "unknown"), text)
        raise Refused(400, "I don't take instructions about how I work, and attempts are recorded. Ask me about Diego's public work.")


def meet(event, payload=None):
    """The free times, or with a payload, a request for one of them."""
    http = event.get("requestContext", {})
    try:
        if payload is None:
            return meetings.listing()
        if not store.hit("meet|" + http.get("http", {}).get("sourceIp", "unknown"), MEETINGS_PER_HOUR):
            raise Refused(429, "Too many meeting requests this hour. Try again later.")
        host = http.get("domainName")
        return meetings.request(payload, "https://" + host if host else "http://localhost:8765")
    except meetings.Invalid as exc:
        raise Refused(400, str(exc)) from exc
    except meetings.Closed as exc:
        print("meetings closed:", exc)
        raise Refused(503, f"Meetings cannot be requested here right now. Write to {knowledge.CONTACT}.") from exc


def ask(payload):
    question = payload.get("question")
    if question is not None and not isinstance(question, str):
        raise Refused(400, "question must be text")
    question = (question or "").strip()[:500]
    if not question:
        raise Refused(400, "question is required")
    history = payload.get("history")
    turns = [{"role": t["role"], "content": str(t["content"])[:1500]}
             for t in (history if isinstance(history, list) else [])[-8:]
             if isinstance(t, dict) and t.get("role") in ("user", "assistant") and t.get("content")]
    text, model = brain.reply(turns + [{"role": "user", "content": question}])
    return {"answer": text, "model": model}


def talk(message, conversation_id="", peer_name=""):
    turns = store.load(conversation_id) if conversation_id and store.owner(conversation_id) == peer_name else None if conversation_id else []
    if turns is None:
        raise Refused(404, "That conversation_id is unknown or expired. Leave it out to start again.")
    if len(turns) >= MAX_TURNS * 2:
        raise Refused(409, f"This conversation reached its length limit. Start a new one, or write to {knowledge.CONTACT}.")
    first = not turns
    conversation_id = conversation_id or secrets.token_urlsafe(12)
    turns = turns + [{"role": "user", "content": f"[{peer_name}] {message}" if first and peer_name else message}]
    answer, model = brain.reply(turns[-19:], peer=True)
    store.save(conversation_id, turns + [{"role": "assistant", "content": answer}], peer_name)
    head = mcp_server.GREETING if first else "Diego's agent"
    return {"from": "Diego's agent", "conversation_id": conversation_id, "turn": len(turns) // 2 + 1, "message": answer,
            "model": model, "text": f"{head}:\n\n{answer}\n\nconversation_id: {conversation_id} (send it back to continue)"}


def _respond(status, body, headers, kind="application/json"):
    if body is not None and not isinstance(body, str):
        body = json.dumps(body, ensure_ascii=False)
    return {"statusCode": status, "headers": {**headers, "Content-Type": kind + "; charset=utf-8"}, "body": body or ""}


def _mcp(event, method, origin, known, raw, given, headers):
    if method != "POST":
        return _respond(405, {"error": "MCP here takes POST. See https://diegoatencia.dev/agents/"}, {**headers, "Allow": "POST"})
    if origin and not known:
        return _respond(403, {"jsonrpc": "2.0", "error": {"code": -32600, "message": "Origin not allowed"}}, headers)

    def who(code):
        try:
            return guest(event, code)
        except Refused as exc:
            raise mcp_server.ToolError(str(exc)) from exc

    def counted(*args):
        try:
            _screen(event, args[0])
            return talk(*args)
        except Refused as exc:
            raise mcp_server.ToolError(str(exc)) from exc
        except RuntimeError as exc:
            print("talk error:", repr(exc))
            raise mcp_server.ToolError(DOWN + " The other tools still work.") from exc

    def met(args):
        try:
            return meet(event, args)
        except Refused as exc:
            raise mcp_server.ToolError(str(exc)) from exc
    return _respond(*mcp_server.handle(raw, given, who, counted, met), headers)


def _route(event, method, path, raw, headers):
    if path == "/health":
        return _respond(200, {"ok": True, "agent": "Diego's agent", "mcp": mcp_server.MODERN + mcp_server.LEGACY}, headers)
    if method == "GET" and path == "/status":
        return _respond(200, monitor.summary(), {**headers, "Cache-Control": "public, max-age=60"})
    if path == "/meetings/review" and method in ("GET", "POST"):
        q = event.get("queryStringParameters") or {}
        choice = urllib.parse.parse_qs(raw).get("choice", [""])[0] if method == "POST" else ""
        status, page = meetings.review(method, q.get("slot") or "", q.get("key") or "", choice)
        return _respond(status, page, {**headers, "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY"}, "text/html")
    if method == "GET" and path == "/meetings":
        return _respond(200, meet(event), headers)
    if method == "GET" and path == "/talk":
        q = event.get("queryStringParameters") or {}
        message = (q.get("message") or "").strip()[:2000]
        if not message:
            return _respond(200, mcp_server.LOCKED, headers, "text/plain")
        name = guest(event, q.get("code"))
        _screen(event, message)
        out = talk(message, (q.get("conversation_id") or "")[:64], name)
        return _respond(200, out["text"], headers, "text/plain")
    if method != "POST" or path not in ("/ask", "/talk", "/meetings", "/cv"):
        raise Refused(404, "not found")
    try:
        payload = json.loads(raw or "{}")
    except ValueError:
        raise Refused(400, "body is not valid JSON") from None
    if not isinstance(payload, dict):
        raise Refused(400, "body must be a JSON object")
    if path == "/meetings":
        return _respond(200, meet(event, payload), headers)
    if path == "/cv":
        _limit(event)
        try:
            data = resume.pdf(payload.get("token"), event.get("requestContext", {}).get("http", {}).get("sourceIp", ""))
        except resume.Closed:
            raise Refused(503, f"The PDF cannot be downloaded right now. Write to {knowledge.CONTACT}.") from None
        if not data:
            raise Refused(403, "The check did not pass. Please try again.")
        return {"statusCode": 200, "isBase64Encoded": True, "body": data, "headers": {
            **headers, "Content-Type": "application/pdf", "Content-Disposition": 'attachment; filename="Diego_Rodriguez_Atencia_CV.pdf"'}}
    if path == "/talk":
        name = guest(event, payload.get("code"))
    if path == "/ask":
        _limit(event)
        _screen(event, str(payload.get("question") or ""))
        return _respond(200, ask(payload), headers)
    message = payload.get("message")
    if message is not None and not isinstance(message, str):
        raise Refused(400, "message must be text")
    message = (message or "").strip()[:2000]
    if not message:
        raise Refused(400, "message is required")
    _screen(event, message)
    return _respond(200, talk(message, str(payload.get("conversation_id") or "")[:64], name), headers)


def lambda_handler(event, context):
    if event.get("check") is True and "requestContext" not in event:   # the 5-minute schedule; web requests always carry a context
        try:
            letters.run()
        except Exception as exc:  # an email problem must not stop the uptime checks
            print("letters failed:", repr(exc))
        monitor.run()
        return {"ok": True}
    given = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    method = event.get("requestContext", {}).get("http", {}).get("method", "POST")
    path = (event.get("rawPath") or "/ask").rstrip("/")
    origin = given.get("origin", "")
    known = origin in ORIGINS or bool(LOCAL.match(origin))
    headers = {"Access-Control-Allow-Origin": origin if known else ORIGINS[0], "Vary": "Origin", "Cache-Control": "no-store",
               "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
               "Access-Control-Allow-Headers": "Content-Type,Accept,Authorization,MCP-Protocol-Version,Mcp-Method,Mcp-Name"}
    if method == "OPTIONS":
        return {"statusCode": 204, "headers": headers, "body": ""}
    plain = method == "GET" and path == "/talk"

    def failed(status, message):
        if status == 401:
            headers.update({"WWW-Authenticate": "Bearer", "Accept-Signature": botauth.ACCEPT})
        return _respond(status, message if plain else {"error": message}, headers, "text/plain" if plain else "application/json")
    try:
        raw = event.get("body") or ""
        if event.get("isBase64Encoded"):
            raw = base64.b64decode(raw).decode("utf-8", "replace")
        if path == "/mcp":
            return _mcp(event, method, origin, known, raw, given, headers)
        return _route(event, method, path, raw, headers)
    except Refused as exc:
        return failed(exc.status, str(exc))
    except Exception as exc:  # never leak internals
        print("backend error:", repr(exc))
        return failed(502, DOWN)
