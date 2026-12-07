import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from subprocess import SubprocessError

from .fifo import DEPTHS, MODES, simulate

STATIC = Path(__file__).resolve().parent / "static"
FILES = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"),
         "/app.js": ("app.js", "text/javascript")}


class Server(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def send(self, status, body, mime="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def data(self, status, payload):
        self.send(status, json.dumps(payload, allow_nan=False).encode())

    def local(self):
        if self.headers.get("Host", "").lower().split(":")[0] in ("127.0.0.1", "localhost"):
            return True
        self.data(403, {"error": "Open ClockBridge on localhost."})
        return False

    def do_GET(self):
        if not self.local():
            return
        if self.path not in FILES:
            self.data(404, {"error": "Page not found."})
            return
        filename, mime = FILES[self.path]
        self.send(200, (STATIC / filename).read_bytes(), mime)

    def do_POST(self):
        if not self.local():
            return
        if self.path != "/api/run":
            self.data(404, {"error": "Page not found."})
            return
        if self.headers.get_content_type() != "application/json":
            self.data(415, {"error": "Send JSON settings."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 1 <= length <= 1024:
                self.data(413, {"error": "Settings must fit in 1 KiB."})
                return
            config = json.loads(self.rfile.read(length))
            if not isinstance(config, dict) or not set(config) <= {"depth", "mode", "cycles", "seed"}:
                raise ValueError("Choose supported simulation settings.")
            self.data(200, simulate(**config))
        except (ValueError, RecursionError) as exc:
            self.data(400, {"error": str(exc)})
        except (RuntimeError, SubprocessError, OSError) as exc:
            self.data(503, {"error": str(exc)})


def main():
    parser = argparse.ArgumentParser(description="Run the SystemVerilog dual-clock FIFO testbench.")
    commands = parser.add_subparsers(dest="command", required=True)
    listen = commands.add_parser("serve")
    listen.add_argument("--port", default=8184, type=int)
    replay = commands.add_parser("simulate")
    replay.add_argument("--depth", choices=DEPTHS, type=int, default=8)
    replay.add_argument("--mode", choices=tuple(MODES), default="write-heavy")
    replay.add_argument("--cycles", default=480, type=int)
    replay.add_argument("--seed", default=42, type=int)
    args = parser.parse_args()
    if args.command == "simulate":
        try:
            summary = simulate(args.depth, args.mode, args.cycles, args.seed)
            print(json.dumps(summary, indent=2))
        except (ValueError, RuntimeError, SubprocessError, OSError) as error:
            parser.error(str(error))
    else:
        with ThreadingHTTPServer(("127.0.0.1", args.port), Server) as server:
            print(f"ClockBridge: http://127.0.0.1:{server.server_port}/", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    main()
