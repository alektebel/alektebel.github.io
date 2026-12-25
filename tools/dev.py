#!/usr/bin/env python3
"""The site and its backend on one local port:  LLM_API_KEY=... python3 tools/dev.py [port]"""
import base64
import http.server
import os
import sys
import threading
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(ROOT, "backend", "ask"))
import app  # noqa: E402

ROUTES = {"/ask", "/talk", "/mcp", "/health", "/status", "/meetings", "/meetings/review", "/cv"}


class Handler(http.server.SimpleHTTPRequestHandler):
    def _route(self):
        url = urllib.parse.urlsplit(self.path)
        if url.path not in ROUTES:
            return super().do_GET() if self.command == "GET" else self.send_error(404)
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode("utf-8", "replace")
        out = app.lambda_handler({
            "rawPath": url.path, "headers": dict(self.headers), "body": body,
            "queryStringParameters": dict(urllib.parse.parse_qsl(url.query)),
            "requestContext": {"http": {"method": self.command, "sourceIp": self.client_address[0]}}}, None)
        data = base64.b64decode(out["body"]) if out.get("isBase64Encoded") else out["body"].encode()
        self.send_response(out["statusCode"])
        for k, v in out["headers"].items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST = do_OPTIONS = _route


def watch():
    while True:
        app.lambda_handler({"check": True}, None)
        time.sleep(20)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    os.chdir(ROOT)
    print(f"http://localhost:{port}/", flush=True)
    threading.Thread(target=watch, daemon=True).start()   # uptime starts from zero on every local run
    http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
