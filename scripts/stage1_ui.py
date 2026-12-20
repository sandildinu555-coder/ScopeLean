"""Run the local, stateless Stage 1 inspector with python -m scripts.stage1_ui."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import webbrowser

import stage1
import stage25

ASSETS = Path(__file__).resolve().parents[1] / "inspector"
PAGES = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"),
         "/app.js": ("app.js", "text/javascript")}


class Inspector(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def log_message(self, *args):
        pass  # Don't persist student statements or queries.

    def send(self, status, data, mime="application/json"):
        body = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        host = f"127.0.0.1:{self.server.server_port}"
        return (self.headers.get("Host") == host and
                self.headers.get("Origin") in (None, "http://" + host))

    def do_GET(self):
        if not self.allowed():
            return self.send(403, {"error":"Local access only."})
        if self.path not in PAGES:
            return self.send(404, {"error":"Unknown page."})
        name, mime = PAGES[self.path]
        self.send(200, (ASSETS / name).read_bytes(), mime)

    def do_POST(self):
        if not self.allowed():
            return self.send(403, {"error":"Local access only."})
        if self.path != "/translate":
            return self.send(404, {"error":"Unknown resource."})
        if self.headers.get_content_type() != "application/json":
            return self.send(415, {"error":"Expected JSON."})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 16384:
                return self.send(413, {"error":"Check the input size."})
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict) or not isinstance(data.get("statement"), str):
                raise ValueError
            version = data.get("engine", "stage25")
            if version not in ("stage1", "stage25"):
                raise ValueError
            engine = stage1 if version == "stage1" else stage25
            context = engine.Context(**data.get("context", {}))
            result = engine.translate(data["statement"], context)
            self.send(200, dict(result.json(), engine=version))
        except (ValueError, TypeError, RecursionError):
            self.send(400, {"error":"Check the statement and selected context."})


def server(port=0):
    return ThreadingHTTPServer(("127.0.0.1", port), Inspector)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--open", action="store_true", help="Open the inspector in the default browser")
    args = parser.parse_args()
    with server(args.port) as app:
        url = f"http://127.0.0.1:{app.server_port}/"
        print(f"ScopeLean is running at {url}  Press Ctrl+C to stop.", flush=True)
        if args.open:
            webbrowser.open(url)
        try:
            app.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
