"""Allowlist-only loopback static server; never serve vault backups, models or credentials."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import argparse
ROOT=Path(__file__).resolve().parent
ALLOWED={"index.html","v3.html","v4.html","v5.html","v6.html","styles.css","core.js","app.js","v2.js","v3.js","store.js","v3-app.js","v4.js","v4-app.js","v5.js","v5-app.js","v6.js","v6-app.js"}
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        name=urlsplit(self.path).path.removeprefix("/") or "index.html"
        if name not in ALLOWED:self.send_error(404);return
        p=ROOT/name
        if p.is_symlink() or not p.is_file():self.send_error(404);return
        b=p.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type",{"html":"text/html; charset=utf-8","js":"text/javascript; charset=utf-8","css":"text/css; charset=utf-8"}[name.rsplit(".",1)[1]])
        self.send_header("Content-Length",str(len(b)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.end_headers();self.wfile.write(b)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--port",type=int,default=8000);a=p.parse_args()
    ThreadingHTTPServer(("127.0.0.1",a.port),Handler).serve_forever()
