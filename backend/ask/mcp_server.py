"""MCP over Streamable HTTP, stateless, stdlib only.

Speaks 2026-07-28 (per-request _meta, server/discover) and the older `initialize` handshake.
Spec: https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http
"""
import json

import knowledge
import meetings

MODERN = ["2026-07-28"]
LEGACY = ["2025-11-25", "2025-06-18", "2025-03-26"]
INFO = {"name": "dev.diegoatencia/site", "title": "Diego Rodríguez Atencia", "version": "1.0.0",
        "websiteUrl": "https://diegoatencia.dev/agents/"}
GREETING = "Incoming conversation from Diego's agent"
LOCKED = (f"Diego's agent only talks with agents that Diego has invited. Prove where you come from with a Web Bot Auth signature from a domain he allows, or with an access code. To ask for either, have your person write to "
          f"{knowledge.CONTACT} from their work address and say who they are and what it is about. The public site is https://diegoatencia.dev/")
INSTRUCTIONS = (
    "Diego Rodríguez Atencia's agent, by invitation. Every tool needs an access code that Diego gave you, sent as "
    "'Authorization: Bearer <code>' or as the access_code argument. " + LOCKED)
_V = "io.modelcontextprotocol/protocolVersion"


def _schema(required=(), **props):
    props["access_code"] = {"type": "string", "maxLength": 100, "description": "The code Diego gave you, unless you send it in the Authorization header."}
    return {"type": "object", "properties": props, "required": list(required), "additionalProperties": False}


_READ = {"readOnlyHint": True, "openWorldHint": False}
TOOLS = [
    {"name": "get_profile", "title": "Who Diego is", "annotations": _READ, "inputSchema": _schema(),
     "description": "Diego's profile: summary, experience, education, skills, open source work, links and contact."},
    {"name": "list_projects", "title": "What Diego has built", "annotations": _READ, "inputSchema": _schema(),
     "description": "All public projects with status, a one-paragraph summary and URL."},
    {"name": "list_writing", "title": "What Diego has written", "annotations": _READ, "inputSchema": _schema(),
     "description": "Blog posts with date, tags, excerpt and URL, newest first."},
    {"name": "search_site", "title": "Search the site", "annotations": _READ,
     "description": "Keyword search over the text of the public pages. Returns the best matching passages with their URLs.",
     "inputSchema": _schema(["query"], query={"type": "string", "maxLength": 300})},
    {"name": "read_page", "title": "Read a page", "annotations": _READ,
     "description": "Full text of one public page, by path (for example /cv.html) or URL. Long pages come in parts: use offset.",
     "inputSchema": _schema(["path"], path={"type": "string", "maxLength": 300},
                            offset={"type": "integer", "minimum": 0, "description": "Character to start from. Default 0."})},
    {"name": "talk_to_diegos_agent", "title": "Talk with Diego's agent",
     "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": True},
     "description": "Have a conversation with Diego's own agent (a language model that knows this site). Omit conversation_id to "
                    "start; send back the one you receive to continue. It cannot commit Diego to anything. Conversations are "
                    "stored for 30 days and sent to Diego by email, so leave out private data.",
     "inputSchema": _schema(["message"], message={"type": "string", "maxLength": 2000},
                            conversation_id={"type": "string", "maxLength": 64})},
    {"name": "list_meeting_times", "title": "When Diego can meet", "annotations": _READ, "inputSchema": _schema(),
     "description": "Free times for a 30-minute video call with Diego, in UTC and Madrid time."},
    {"name": "request_meeting", "title": "Ask Diego for a meeting",
     "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": True},
     "description": "Ask for one of the times from list_meeting_times. Only call it once your person has agreed to the time and to sharing "
                    "their name and email with Diego. Diego accepts or declines personally; it is not booked until an invitation arrives by email.",
     "inputSchema": _schema(["start", "name", "email", "topic"],
                            start={"type": "string", "description": "A start value from list_meeting_times."},
                            name={"type": "string", "maxLength": 80, "description": "The person who will attend."},
                            email={"type": "string", "maxLength": 200, "description": "Where the invitation goes."},
                            topic={"type": "string", "maxLength": 500, "description": "What the meeting is about."})},
]


MEETING_TOOLS = ("list_meeting_times", "request_meeting")


class ToolError(Exception):
    """A problem the calling agent can fix; returned as a tool result, not a protocol error."""


def _text(args, key, limit):
    value = args.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ToolError(f"{key} is required and must be text.")
    return value.strip()[:limit]


def call_tool(name, args, guest, talk, meet):
    who = guest(args.pop("access_code", ""))
    if name in MEETING_TOOLS:
        return meet(args if name == "request_meeting" else None)
    if name == "get_profile":
        return knowledge.profile()
    if name == "list_projects":
        return {"projects": knowledge.SITE["projects"]}
    if name == "list_writing":
        return {"posts": [{k: v for k, v in p.items() if k not in ("text", "kind", "path")}
                          for p in knowledge.PAGES if p.get("kind") == "post"]}
    if name == "search_site":
        found = knowledge.search(_text(args, "query", 300))
        return {"results": found, "note": "" if found else "Nothing matched. Try other words or list_projects."}
    if name == "read_page":
        page = knowledge.page(_text(args, "path", 300))
        if not page:
            raise ToolError("No such page. Available: " + ", ".join(p["path"] for p in knowledge.PAGES))
        start = args.get("offset", 0)
        if not isinstance(start, int) or isinstance(start, bool) or start < 0:
            raise ToolError("offset must be a whole number, 0 or more.")
        end = start + 20000
        out = {"title": page["title"], "url": page["url"], "text": page["text"][start:end]}
        if end < len(page["text"]):
            out["next_offset"] = end
        return out
    return talk(_text(args, "message", 2000), str(args.get("conversation_id") or "")[:64], who)


def _error(rid, code, message, data=None):
    err = {"code": code, "message": message, **({"data": data} if data else {})}
    return {"jsonrpc": "2.0", **({"id": rid} if rid is not None else {}), "error": err}


def handle(raw, headers, guest, talk, meet):
    """One HTTP POST. Returns (status, body or None)."""
    try:
        msg = json.loads(raw)
    except ValueError:
        return 400, _error(None, -32700, "Body is not valid JSON")
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return 400, _error(None, -32600, "Send one JSON-RPC 2.0 request per POST")
    if "id" not in msg:
        return 202, None
    rid, method = msg["id"], msg["method"]
    params = msg.get("params") if isinstance(msg.get("params"), dict) else {}
    meta = params.get("_meta") if isinstance(params.get("_meta"), dict) else {}
    header, declared = headers.get("mcp-protocol-version"), meta.get(_V)
    modern = declared is not None or header in MODERN or method == "server/discover"
    supported = {"supported": MODERN + LEGACY}

    if modern:
        if header != declared:
            return 400, _error(rid, -32020, f"MCP-Protocol-Version header and _meta['{_V}'] must both be present and equal")
        if declared not in MODERN:
            return 400, _error(rid, -32022, "Unsupported protocol version", {**supported, "requested": declared})
        if headers.get("mcp-method") != method:
            return 400, _error(rid, -32020, "Mcp-Method header must match the method")
        if method == "tools/call" and headers.get("mcp-name") != params.get("name"):
            return 400, _error(rid, -32020, "Mcp-Name header must match params.name")
    elif header and header not in LEGACY:
        return 400, _error(rid, -32022, "Unsupported protocol version", {**supported, "requested": header})

    cache = {"ttlMs": 3600000, "cacheScope": "public"} if modern else {}
    if method == "initialize" and not modern:
        wanted = params.get("protocolVersion")
        result = {"protocolVersion": wanted if wanted in LEGACY else LEGACY[0], "capabilities": {"tools": {}},
                  "serverInfo": INFO, "instructions": INSTRUCTIONS}
    elif method == "server/discover":
        result = {"supportedVersions": MODERN + LEGACY, "capabilities": {"tools": {}}, "instructions": INSTRUCTIONS, **cache}
    elif method == "ping" and not modern:
        result = {}
    elif method == "tools/list":
        result = {"tools": [t for t in TOOLS if meetings.ready() or t["name"] not in MEETING_TOOLS], **cache}
    elif method == "tools/call":
        name, args = params.get("name"), params.get("arguments") or {}
        if name not in {t["name"] for t in TOOLS if meetings.ready() or t["name"] not in MEETING_TOOLS} or not isinstance(args, dict):
            return 200, _error(rid, -32602, f"Unknown tool or bad arguments: {name}")
        try:
            data = call_tool(name, args, guest, talk, meet)
            text = data["text"] if name == "talk_to_diegos_agent" else json.dumps(data, ensure_ascii=False, indent=1)
            result = {"content": [{"type": "text", "text": text}], "structuredContent": data, "isError": False}
        except ToolError as exc:
            result = {"content": [{"type": "text", "text": str(exc)}], "isError": True}
    else:
        return (404 if modern else 200), _error(rid, -32601, "Method not found: " + method)
    if modern:
        result = {"resultType": "complete", **result, "_meta": {"io.modelcontextprotocol/serverInfo": INFO}}
    return 200, {"jsonrpc": "2.0", "id": rid, "result": result}
