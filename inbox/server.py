"""One-page web app for the Approval Inbox. Run: python -m inbox.server

Uses only Python's built-in web server and the assistant's real code.
It listens on this computer only (127.0.0.1), so nobody else can reach it.
"""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from assistant import Request

from .core import Inbox, describe, detail

PAGE = Path(__file__).with_name("index.html")
box = Inbox()


def state():
    return {
        "items": [
            {
                "id": item.id,
                "status": item.status,
                "tool": item.action.tool,
                "summary": describe(item.action),
                "detail": detail(item.action),
                "customer": item.request.customer_id or "not verified",
                "outcome": item.outcome,
            }
            for item in box.items
        ],
        "done": {
            "emails": box.done.emails,
            "discounts": box.done.discounts,
            "meetings": box.done.meetings,
        },
        "score": box.score,
    }


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, kind="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            self.send(200, PAGE.read_bytes(), "text/html")
        elif self.path == "/api/state":
            self.send(200, state())
        else:
            self.send(404, {"error": "not found"})

    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            if self.path == "/api/chat":
                request = Request(message=str(body.get("message", "")), customer_id=body.get("customer_id") or None)
                result, verdict = box.try_it(request)
                self.send(200, {"replies": result.replies, "log": result.log, "verdict": verdict})
            elif self.path == "/api/lead":
                result, verdict = box.try_lead(
                    str(body.get("company", "")), str(body.get("email", "")), str(body.get("notes", ""))
                )
                self.send(200, {"verdict": verdict})
            elif self.path == "/api/decide":
                box.decide(int(body["id"]), bool(body["approve"]))
                self.send(200, state())
            else:
                self.send(404, {"error": "not found"})
        except (ValueError, KeyError, TypeError) as problem:
            self.send(400, {"error": str(problem)})

    def log_message(self, *args):
        pass  # keep the terminal quiet


if __name__ == "__main__":
    print("Approval Inbox is running. Open http://127.0.0.1:8000 in your browser. Press Ctrl+C to stop.")
    HTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
