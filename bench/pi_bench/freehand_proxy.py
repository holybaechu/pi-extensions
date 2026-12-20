"""Inside a Freehand arm's container: forwards Freehand's Messages API calls to Anthropic with a subscription token.

Freehand sends its key as `x-api-key`, which a subscription (OAuth) token cannot use. This proxy sends the token as
`Authorization: Bearer`, adds the OAuth betas, and puts the Claude Code identity line ahead of the system prompt, which
the API asks of a subscription request. Pi's own Anthropic provider does the same for the Pi arms, so both arms reach the
model on the same terms. Nothing else in a request or a response changes. Standard library only, Python 3.9+.

  python3 freehand_proxy.py PORT TOKEN_FILE UPSTREAM LOG
"""

from __future__ import annotations

import http.client
import json
import sys
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

IDENTITY = "You are Claude Code, Anthropic's official CLI for Claude."
BETAS = ("claude-code-20250219", "oauth-2025-04-20")
HOP = {"connection", "keep-alive", "transfer-encoding", "content-length", "host", "x-api-key", "authorization"}


def with_identity(body: bytes) -> bytes:
    data = json.loads(body)
    system = data.get("system")
    blocks = [{"type": "text", "text": system}] if isinstance(system, str) else list(system or [])
    if not (blocks and blocks[0].get("text") == IDENTITY):
        blocks.insert(0, {"type": "text", "text": IDENTITY})
    data["system"] = blocks
    return json.dumps(data).encode()


def summary(body: bytes) -> dict:
    """What the audit log keeps of a request: the settings that decide its cost, never its content."""
    try:
        data = json.loads(body)
    except ValueError:
        return {}
    keep = ("model", "max_tokens", "thinking", "output_config", "stream", "cache_control")
    return {key: data[key] for key in keep if key in data} | {"tools": [t.get("name") for t in data.get("tools", [])]}


class Proxy(BaseHTTPRequestHandler):
    token = ""
    upstream = urllib.parse.urlsplit("https://api.anthropic.com")
    log_path = ""
    lock = threading.Lock()
    protocol_version = "HTTP/1.1"

    def log_message(self, *args) -> None:
        pass

    def audit(self, record: dict) -> None:
        with self.lock, open(self.log_path, "a", encoding="utf-8") as log:
            log.write(json.dumps(record) + "\n")

    def do_POST(self) -> None:
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.path.split("?")[0].endswith("/messages"):
            body = with_identity(body)
        headers = {key: value for key, value in self.headers.items() if key.lower() not in HOP}
        betas = [b.strip() for b in headers.pop("anthropic-beta", "").split(",") if b.strip()]
        headers = {key: value for key, value in headers.items() if key.lower() != "anthropic-beta"}
        headers |= {
            "authorization": f"Bearer {self.token}",
            "anthropic-beta": ",".join([*BETAS, *(b for b in betas if b not in BETAS)]),
            "user-agent": "claude-cli/2.1.2 (external, cli)",
            "x-app": "cli",
            "content-length": str(len(body)),
        }
        secure = self.upstream.scheme == "https"
        conn = (http.client.HTTPSConnection if secure else http.client.HTTPConnection)(
            self.upstream.hostname, self.upstream.port or (443 if secure else 80), timeout=600
        )
        path = self.upstream.path.rstrip("/") + self.path
        try:
            conn.request("POST", path, body=body, headers=headers)
            resp = conn.getresponse()
        except OSError as error:
            self.audit({"path": self.path, "error": str(error)})
            message = json.dumps({"type": "error", "error": {"type": "api_error", "message": f"proxy: {error}"}})
            self.send_response(502)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(message)))
            self.end_headers()
            self.wfile.write(message.encode())
            return
        self.audit({"path": self.path, "status": resp.status, **summary(body)})
        self.send_response(resp.status)
        for key, value in resp.getheaders():
            if key.lower() not in HOP:
                self.send_header(key, value)
        self.send_header("transfer-encoding", "chunked")
        self.end_headers()
        while chunk := resp.read1(65536):
            self.wfile.write(b"%x\r\n%s\r\n" % (len(chunk), chunk))
            self.wfile.flush()
        self.wfile.write(b"0\r\n\r\n")
        conn.close()


def main() -> None:
    port, token_file, upstream, log_path = sys.argv[1:5]
    with open(token_file, encoding="utf-8") as f:
        Proxy.token = f.read().strip()
    Proxy.upstream = urllib.parse.urlsplit(upstream)
    Proxy.log_path = log_path
    ThreadingHTTPServer(("127.0.0.1", int(port)), Proxy).serve_forever()


if __name__ == "__main__":
    main()
