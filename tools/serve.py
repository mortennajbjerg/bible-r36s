#!/usr/bin/env python3
"""Small web server for reading the Bible from a phone/PC on the same network.

Run:   python3 tools/serve.py            (port 8080)
       python3 tools/serve.py 9000       (another port)

Then open http://<computer-ip>:8080 on the phone.
The Bible also works completely without this server – just open dist/site/index.html
directly in the browser (file://).
"""

import http.server
import os
import socket
import socketserver
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "dist", "site")


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=SITE, **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "max-age=600")
        super().end_headers()


def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    if not os.path.isdir(SITE):
        sys.exit("dist/site does not exist – run first: python3 tools/build.py")
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.ThreadingTCPServer(("0.0.0.0", port), Handler) as httpd:
        print("Serving the Bible at:")
        print("  http://localhost:%d" % port)
        print("  http://%s:%d   (same network)" % (local_ip(), port))
        print("Press Ctrl+C to stop")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nstopping")


if __name__ == "__main__":
    main()
