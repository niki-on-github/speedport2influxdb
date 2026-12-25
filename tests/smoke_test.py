"""Run speedport_status.py once against fake Speedport and InfluxDB servers."""
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

STATUS = [
    {"vartype": "value", "varid": "dsl_downstream", "varvalue": "100000"},
    {"vartype": "value", "varid": "dsl_upstream", "varvalue": "40000"},
    {"vartype": "value", "varid": "dsl_link_status", "varvalue": "online"},
    {"vartype": "value", "varid": "onlinestatus", "varvalue": "online"},
    {"vartype": "status", "varid": "status", "varvalue": "online"},
]
EXPECTED = (
    "dsl_status,host=speedport "
    "connected=true,downstream=100000i,link=true,online=true,upstream=40000i"
)

written = []
received = threading.Event()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps(STATUS).encode()
        self.send_response(200 if self.path == "/data/Status.json" else 404)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"])).decode()
        self.send_response(204)
        self.end_headers()
        written.append((self.path, self.headers["Authorization"], body))
        received.set()

    def log_message(self, *args):
        pass


server = HTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}"

script = sys.argv[1] if len(sys.argv) > 1 else "speedport_status.py"
proc = subprocess.Popen(
    [sys.executable, "-u", script],
    env={**os.environ, "SPEEDPORT_URL": url, "INFLUX_URL": url,
         "INFLUX_TOKEN": "token", "INFLUX_ORG": "org"},
)
try:
    if not received.wait(30):
        sys.exit("FAIL: nothing was written to InfluxDB")
finally:
    proc.kill()
    proc.wait()

path, auth, body = written[0]
assert path.startswith("/api/v2/write?") and "bucket=speedport" in path, path
assert auth == "Token token", auth
assert body == EXPECTED, body
print("OK:", body)
