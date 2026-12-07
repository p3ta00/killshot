#!/usr/bin/env python3
"""
Killshot HTTPS File Server
Generates a self-signed cert and serves the workspace directory over TLS.

Usage:
  python3 serve_https.py [--port 443] [--dir /path/to/workspace]
"""

import argparse
import os
import ssl
import subprocess
import tempfile
from http.server import HTTPServer, SimpleHTTPRequestHandler


class SilentHandler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print(f"[*] {self.address_string()} - {fmt % args}")

    def log_error(self, fmt, *args):
        pass


def gen_cert(certfile, keyfile):
    subprocess.run([
        "openssl", "req", "-x509", "-newkey", "rsa:2048",
        "-keyout", keyfile, "-out", certfile,
        "-days", "7", "-nodes",
        "-subj", "/CN=localhost/O=Microsoft Corporation/C=US",
    ], check=True, capture_output=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=443)
    parser.add_argument("--bind", default="127.0.0.1")
    parser.add_argument(
        "--dir", default=os.environ.get("WORKSPACE", os.path.expanduser("~/killshot")),
    )
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")

    os.chdir(args.dir)

    with tempfile.TemporaryDirectory() as td:
        certfile = os.path.join(td, "cert.pem")
        keyfile  = os.path.join(td, "key.pem")
        gen_cert(certfile, keyfile)
        print(f"[+] Self-signed cert generated")

        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(certfile, keyfile)

        httpd = HTTPServer((args.bind, args.port), SilentHandler)
        httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)

        if args.bind not in {"127.0.0.1", "::1"}:
            print("[!] Network-visible server: files have no HTTPS authentication")
        print(f"[+] HTTPS server listening on {args.bind}:{args.port} serving {args.dir}")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n[*] Stopped")


if __name__ == "__main__":
    main()
