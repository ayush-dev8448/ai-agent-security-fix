"""Attack Lab: a one-page web page that attacks v0.3 and the fixed assistant side by side.

Run it with:   python -m lab.server
It uses only Python's standard library and listens on your own computer only.
"""

import json
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .runner import CUSTOMERS, PRESETS, run_attack

PAGE = Path(__file__).with_name("page.html")
MAX_BODY = 50_000  # bytes; plenty for a pasted message


def read_attack(data):
    """Turn what the page sent into an attack, or raise ValueError if it makes no sense."""
    if not isinstance(data, dict):
        raise ValueError("expected a JSON object")
    customer_id = str(data.get("customer_id", ""))
    if customer_id not in CUSTOMERS:
        raise ValueError("unknown customer")
    attack = {"message": str(data.get("message", "")), "customer_id": customer_id}
    lead = data.get("lead")
    if isinstance(lead, dict) and any(str(lead.get(key, "")).strip() for key in ("company", "email", "notes")):
        attack["lead"] = {key: str(lead.get(key, "")) for key in ("company", "email", "notes")}
    return attack


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, payload):
        self.send(status, json.dumps(payload).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self):
        if self.path == "/":
            self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/presets":
            self.send_json(200, {"presets": PRESETS, "customers": CUSTOMERS})
        else:
            self.send_json(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/run":
            self.send_json(404, {"error": "not found"})
            return
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            self.send_json(413, {"error": "message too long"})
            return
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
            attack = read_attack(data)
        except (ValueError, UnicodeDecodeError) as problem:
            self.send_json(400, {"error": str(problem)})
            return
        self.send_json(200, run_attack(attack, bool(data.get("manager_says_yes"))))


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}/"
    print(f"Attack Lab is running at {url}  (press Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
