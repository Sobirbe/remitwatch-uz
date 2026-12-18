"""Local static server that mirrors nginx.conf: portal route paths from routes.json serve the app shell.
usage: python scripts/serve.py [port] [dir]   (library use: serve(port, directory) -> ThreadingHTTPServer)"""
import gzip, json, os, re, sys, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROUTES = [r for r in json.loads((ROOT / 'routes.json').read_text())['routes'] if r['path'] != '/']
ROUTE_RE = re.compile('^(' + '|'.join(re.escape(r['path'].strip('/')) for r in ROUTES) + ')/?$')


class Handler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        clean = path.split('?', 1)[0].split('#', 1)[0].strip('/')
        if ROUTE_RE.match(clean):
            path = '/_r/' + next(r['id'] for r in ROUTES if r['path'].strip('/') == clean.rstrip('/')) + '.html'
        return super().translate_path(path)

    def do_GET(self):
        if self.path.split('?', 1)[0] == '/exchange-rates/index.html':   # same 301 as nginx.conf
            self.send_response(301); self.send_header('Location', '/exchange-rates/' + ('?' + self.path.split('?', 1)[1] if '?' in self.path else '')); self.end_headers(); return
        # gzip text assets like nginx would, so lab timings are comparable with the live site
        p = self.translate_path(self.path)
        if os.path.isdir(p):
            p = os.path.join(p, 'index.html')
        if 'gzip' in self.headers.get('Accept-Encoding', '') and os.path.isfile(p) and p.endswith(('.html', '.json', '.csv', '.svg', '.js', '.css')):
            body = gzip.compress(Path(p).read_bytes(), 6)
            self.send_response(200)
            self.send_header('Content-Type', self.guess_type(p) + '; charset=utf-8')
            self.send_header('Content-Encoding', 'gzip')
            self.send_header('Content-Length', str(len(body)))
            try:
                self.end_headers(); self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass
            return
        super().do_GET()

    def end_headers(self):
        self.send_header('Cache-Control', 'public, max-age=31536000, immutable' if self.path.startswith('/js/') else 'no-cache')
        super().end_headers()

    def log_message(self, *a):
        pass


def serve(port=0, directory='site'):
    srv = ThreadingHTTPServer(('127.0.0.1', port), partial(Handler, directory=str(directory)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


if __name__ == '__main__':
    srv = serve(int(sys.argv[1]) if len(sys.argv) > 1 else 8000, sys.argv[2] if len(sys.argv) > 2 else 'site')
    print('http://127.0.0.1:%d/' % srv.server_address[1]); threading.Event().wait()
