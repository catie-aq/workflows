"""The downloads of helm-setup survive a server that refuses the first connection."""

import re
import shlex
import socket
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ACTION = Path(__file__).parent / "action.yml"
# The options of each curl call, up to its output file or its URL.
CURL_OPTIONS = re.compile(r"\bcurl ((?:-(?!o )\S+ (?:\d+ )?)+)")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass


def curl_options() -> list[str]:
    return [match.strip() for match in CURL_OPTIONS.findall(ACTION.read_text())]


def test_every_download_is_found():
    calls = [
        line for line in ACTION.read_text().splitlines() if re.search(r"\bcurl -", line)
    ]
    assert len(calls) == len(curl_options()) > 0


def test_a_refused_connection_is_retried():
    # One run per distinct set of options: curl does not count a refused
    # connection as a transient error, so --retry alone gives up at once.
    for options in sorted(set(curl_options())):
        with socket.socket() as free:
            free.bind(("127.0.0.1", 0))
            port = free.getsockname()[1]
        servers = []

        def serve_late(port=port, servers=servers):
            time.sleep(0.5)
            server = HTTPServer(("127.0.0.1", port), Handler)
            servers.append(server)
            server.serve_forever()

        thread = threading.Thread(target=serve_late, daemon=True)
        thread.start()
        result = subprocess.run(
            [
                "curl",
                *shlex.split(options),
                "--noproxy",
                "*",
                f"http://127.0.0.1:{port}/",
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
        while not servers:
            time.sleep(0.05)
        servers[0].shutdown()
        servers[0].server_close()
        thread.join()
        assert result.returncode == 0, f"curl {options}: {result.stderr}"
        assert result.stdout == "ok"
