#!/usr/bin/env python3
"""Build every file agents read, from backend/ask/site.json, blog/posts.json and the public pages.

    python3 tools/build_agent_files.py          # writes the files
    python3 tools/build_agent_files.py --check  # exits 1 if any is out of date

Edit site.json, not the outputs. The contact address is taken from the home page.
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEETINGS = False
SITE = "https://diegoatencia.dev"
API = "https://20rv2a9if4.execute-api.eu-west-1.amazonaws.com"


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as fh:
        return fh.read()


def page_text(source):
    source = re.sub(r"<(script|style|svg|nav|noscript|template)\b.*?</\1>|<!--.*?-->|<head\b.*?</head>", " ", source, flags=re.S | re.I)
    source = re.sub(r"<(p|div|li|h[1-6]|tr|section|article|br|pre|dt|dd|blockquote|figure)\b[^>]*>", "\n", source, flags=re.I)
    text = html.unescape(re.sub(r"<[^>]+>", " ", source))
    lines = (re.sub(r"\s+", " ", line).strip() for line in text.split("\n"))
    return "\n".join(line for line in lines if line)


def main():
    site = json.loads(read("backend/ask/site.json"))
    contact = re.search(r'href="mailto:([^"?]+)', read("index.html")).group(1)
    posts = json.loads(read("blog/posts.json"))["posts"]
    # Pages an owner marked noindex are not for agents either.
    listed = [(p["path"], p["title"]) for p in site["pages"]]
    pages = []
    for path, title in listed:
        source = read(path.lstrip("/") + ("index.html" if path.endswith("/") else ""))
        if "noindex" not in source[:6000]:
            pages.append({"path": path, "url": SITE + path, "title": title, "text": page_text(source)})
    for post in posts:
        path = f"/blog/{post['slug']}.html"
        if not os.path.exists(os.path.join(ROOT, path.lstrip("/"))):
            # The post's file has another name; find it by title rather than publish a dead link.
            print("no page for post:", post["slug"])
            continue
        pages.append({"path": path, "url": SITE + path, "title": post["title"], "kind": "post", "date": post["date"],
                      "tags": post["tags"], "excerpt": post["excerpt"], "text": page_text(read(path.lstrip("/")))})
    writing = [{k: p[k] for k in ("title", "url", "date", "tags", "excerpt")} for p in pages if p.get("kind") == "post"]
    profile = {"contact": contact, **{k: v for k, v in site.items() if k not in ("projects", "pages")}}

    def dump(value):
        return json.dumps(value, ensure_ascii=False, indent=2) + "\n"

    # Set to True once Google is connected, together with MEET in orb.js and the hidden part of agents/index.html.
    meet = f"""- Meetings: GET {API}/meetings lists free times; POST {API}/meetings with JSON {{"start", "name", "email", "topic"}} asks for one, with your person's consent. For people: {SITE}/meet/
"""
    talk = f"""## Talk or connect

This site has its own agent, which speaks for Diego. You are welcome to talk with it; nothing here is required to read the site.

- Fetch only: GET {API}/talk?message=your+text (plain text; add &conversation_id=... from the reply to continue)
- HTTP: POST {API}/talk with JSON {{"message": "...", "conversation_id": "..."}}
- MCP (Streamable HTTP, no login): {API}/mcp
- OpenAPI: {SITE}/openapi.json
{meet if MEETINGS else ""}
Conversations with the agent are stored for 30 days and sent to Diego by email. It cannot make commitments for Diego. For those, write to {contact}.
"""
    data = f"""## Data

- [Profile]({SITE}/api/profile.json): experience, education, skills, links
- [Projects]({SITE}/api/projects.json): status, summary and URL of each one
- [Writing]({SITE}/api/writing.json): posts with dates and excerpts
- [Everything in one file]({SITE}/llms-full.txt)
"""
    head = f"# {site['name']}\n\n> {site['headline']}\n\n{site['summary']}\n\nContact: {contact}\n\n"
    projects = "## Projects\n\n" + "\n".join(f"- [{p['name']}]({p['url']}) ({p['status']}): {p['summary']}" for p in site["projects"]) + "\n"
    posts_md = "## Writing\n\n" + "\n".join(f"- [{p['title']}]({p['url']}) ({p['date']}): {p['excerpt']}" for p in writing) + "\n"
    pages_md = "## Pages\n\n" + "\n".join(f"- [{p['title']}]({p['url']})" for p in pages if p.get("kind") != "post") + "\n"

    cv = "## Experience\n\n" + "\n".join(
        f"### {j['company']}, {j['role']} ({j['period']})\n\n" + "\n".join("- " + h for h in j["highlights"]) + "\n" for j in site["experience"])
    cv += "\n## Education\n\n" + "\n".join("- " + e for e in site["education"])
    cv += "\n\n## Skills\n\n" + "\n".join(f"- {k}: {v}" for k, v in site["skills"].items())
    cv += "\n\n## Open source\n\n" + "\n".join("- " + e for e in site["open_source"])
    cv += f"\n\n## Away from the desk\n\n{site['away_from_desk']}\n\n## Open questions\n\n" + "\n".join("- " + q for q in site["open_questions"]) + "\n"
    full_posts = "\n".join(f"\n# {p['title']}\n\n{p['url']} ({p['date']})\n\n{p['text']}\n" for p in pages if p.get("kind") == "post")

    message = {"message": {"type": "string", "maxLength": 2000}, "conversation_id": {"type": "string"}, "your_name": {"type": "string"}}
    reply = {"type": "object", "properties": {"from": {"type": "string"}, "conversation_id": {"type": "string"}, "turn": {"type": "integer"},
                                              "message": {"type": "string"}, "model": {"type": "string"}, "text": {"type": "string"}}}

    def query(name, required=False):
        return {"name": name, "in": "query", "required": required, "schema": {"type": "string"}}

    def static(name, summary):
        return {"get": {"operationId": name, "summary": summary, "servers": [{"url": SITE}],
                        "responses": {"200": {"description": "OK", "content": {"application/json": {}}}}}}
    openapi = {
        "openapi": "3.1.0",
        "info": {"title": site["name"], "version": "1.0.0", "description": "Public profile data and a conversation with Diego's agent. No login."},
        "servers": [{"url": API}],
        "paths": {
            "/api/profile.json": static("getProfile", "Diego's profile"),
            "/api/projects.json": static("listProjects", "Public projects"),
            "/api/writing.json": static("listWriting", "Blog posts"),
            "/talk": {
                "get": {"operationId": "talkByFetch", "summary": "Talk with Diego's agent, plain text",
                        "parameters": [query("message", True), query("conversation_id"), query("name")],
                        "responses": {"200": {"description": "The agent's reply", "content": {"text/plain": {}}}}},
                "post": {"operationId": "talk", "summary": "Talk with Diego's agent",
                         "requestBody": {"required": True, "content": {"application/json": {"schema": {
                             "type": "object", "required": ["message"], "properties": message}}}},
                         "responses": {"200": {"description": "The agent's reply", "content": {"application/json": {"schema": reply}}},
                                       "404": {"description": "Unknown or expired conversation"}, "429": {"description": "Hourly limit reached"}}}},
            "/meetings": {
                "get": {"operationId": "listMeetingTimes", "summary": "Free times for a 30-minute video call with Diego",
                        "responses": {"200": {"description": "Free times, in UTC and Madrid time"}, "503": {"description": "Meetings are closed"}}},
                "post": {"operationId": "requestMeeting", "summary": "Ask for one of the free times. Diego accepts or declines personally",
                         "requestBody": {"required": True, "content": {"application/json": {"schema": {
                             "type": "object", "required": ["start", "name", "email", "topic"],
                             "properties": {k: {"type": "string"} for k in ("start", "name", "email", "topic")}}}}},
                         "responses": {"200": {"description": "Waiting for Diego"}, "400": {"description": "Not a free time, or something is missing"},
                                       "429": {"description": "Too many requests this hour"}}}}}}

    sys.path.insert(0, os.path.join(ROOT, "backend", "ask"))
    sys.dont_write_bytecode = True
    from mcp_server import INFO, LEGACY, MODERN
    card = {"$schema": "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json", **INFO,
            "description": "Diego's profile, projects and writing, and a conversation with Diego's agent.",
            "remotes": [{"type": "streamable-http", "url": API + "/mcp", "supportedProtocolVersions": MODERN + LEGACY}]}
    catalog = {"specVersion": "1.0", "entries": [{"identifier": "urn:air:diegoatencia.dev:mcp:site",
                                                  "type": "application/mcp-server-card+json", "url": SITE + "/.well-known/mcp/server-card.json"}]}
    urls = "\n".join(f"  <url><loc>{html.escape(p['url'])}</loc>" + (f"<lastmod>{p['date']}</lastmod>" if "date" in p else "") + "</url>" for p in pages)

    if not MEETINGS:
        del openapi["paths"]["/meetings"]
    outputs = {
        "backend/ask/pages.json": json.dumps({"contact": contact, "pages": pages}, ensure_ascii=False, indent=0) + "\n",
        "llms.txt": head + talk + "\n" + data + "\n" + projects + "\n" + posts_md + "\n" + pages_md,
        "llms-full.txt": head + talk + "\n" + cv + "\n" + projects + full_posts,
        "api/profile.json": dump(profile),
        "api/projects.json": dump({"projects": site["projects"]}),
        "api/writing.json": dump({"posts": writing}),
        "openapi.json": dump(openapi),
        ".well-known/ai-catalog.json": dump(catalog),
        ".well-known/mcp/server-card.json": dump(card),
        "sitemap.xml": f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>\n',
        "robots.txt": f"# People, search engines and AI agents are all welcome.\n# Agents: {SITE}/llms.txt\nUser-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n",
        # Pages runs Jekyll, which skips dot folders unless told otherwise.
        "_config.yml": 'include: [".well-known"]\nexclude: [backend, tools, README.md]\n',
    }
    stale = []
    for path, content in outputs.items():
        full = os.path.join(ROOT, path)
        old = read(path) if os.path.exists(full) else None
        if old == content:
            continue
        stale.append(path)
        if "--check" not in sys.argv:
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as fh:
                fh.write(content)
    print(("out of date: " if "--check" in sys.argv else "written: ") + (", ".join(stale) or "nothing"))
    return 1 if stale and "--check" in sys.argv else 0


if __name__ == "__main__":
    sys.exit(main())
