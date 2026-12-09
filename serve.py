"""Preview the built site with the same nested error pages as Cloudflare Pages."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DIST = Path(__file__).resolve().parent / 'dist'


class PreviewHandler(SimpleHTTPRequestHandler):
    def list_directory(self, path):
        self.send_error(404)

    def send_error(self, code, message=None, explain=None):
        if code == 404:
            target = Path(self.translate_path(self.path))
            for folder in (target, *target.parents):
                if not folder.is_relative_to(DIST):
                    break
                page = folder / '404.html'
                if page.is_file():
                    body = page.read_bytes()
                    self.send_response(404)
                    self.send_header('Content-Type', 'text/html; charset=utf-8')
                    self.send_header('Content-Length', str(len(body)))
                    self.end_headers()
                    if self.command != 'HEAD':
                        self.wfile.write(body)
                    return
        super().send_error(code, message, explain)


if __name__ == '__main__':
    with ThreadingHTTPServer(('127.0.0.1', 8080), partial(PreviewHandler, directory=DIST)) as server:
        print('http://127.0.0.1:8080/', flush=True)
        server.serve_forever()
