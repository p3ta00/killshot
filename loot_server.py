from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os
ROOT=Path('/home/p3ta/dev/01-projects/avbypass')
UPLOAD=ROOT/'loot'
os.chdir(ROOT)
class H(SimpleHTTPRequestHandler):
    def do_PUT(self):
        rel=self.path.removeprefix('/upload/').lstrip('/')
        dst=(UPLOAD/rel).resolve()
        if not str(dst).startswith(str(UPLOAD.resolve())):
            self.send_error(403); return
        dst.parent.mkdir(parents=True,exist_ok=True)
        data=self.rfile.read(int(self.headers.get('Content-Length','0')))
        dst.write_bytes(data)
        self.send_response(201); self.end_headers(); self.wfile.write(b'ok')
ThreadingHTTPServer(('192.168.211.2',8000),H).serve_forever()
