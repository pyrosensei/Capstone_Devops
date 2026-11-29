"""Serve a read-only Git repository on a private container bridge."""

import argparse
import os
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit


class GitHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        target = urlsplit(self.path)
        if target.path != "/signaltrace.git/info/refs" or target.query != "service=git-upload-pack":
            self.send_error(404)
            return
        self.serve_git(target)

    def do_POST(self):
        target = urlsplit(self.path)
        if target.path != "/signaltrace.git/git-upload-pack":
            self.send_error(404)
            return
        self.serve_git(target)

    def serve_git(self, target):
        size = int(self.headers.get("Content-Length", "0"))
        if not 0 <= size <= 1_048_576:
            self.send_error(413)
            return
        response = subprocess.run(
            ["git", "http-backend"],
            input=self.rfile.read(size),
            stdout=subprocess.PIPE,
            env=os.environ | {
                "REQUEST_METHOD": self.command,
                "PATH_INFO": target.path,
                "QUERY_STRING": target.query,
                "CONTENT_LENGTH": str(size),
                "CONTENT_TYPE": self.headers.get("Content-Type", ""),
                "HTTP_GIT_PROTOCOL": self.headers.get("Git-Protocol", ""),
            },
            check=True,
        ).stdout
        headers, body = response.split(b"\r\n\r\n", 1)
        fields = dict(line.decode().split(": ", 1) for line in headers.split(b"\r\n"))
        self.send_response(int(fields.pop("Status", "200").split()[0]))
        for key, value in fields.items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("address")
    parser.add_argument("port", type=int)
    args = parser.parse_args()
    ThreadingHTTPServer((args.address, args.port), GitHandler).serve_forever()
