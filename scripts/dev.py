"""Rebuild on page refresh. Serve only the validated distribution over loopback."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import subprocess
import sys
from urllib.parse import urlsplit


class Preview(SimpleHTTPRequestHandler):
    def __init__(self, *args):
        super().__init__(*args, directory='dist')

    def do_GET(self):
        if urlsplit(self.path).path in ('/', '/index.html'):
            if subprocess.call([sys.executable, 'scripts/build.py']):
                self.send_error(500, 'Build failed. See the terminal.')
                return
        super().do_GET()

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()


if __name__ == '__main__':
    subprocess.run([sys.executable, 'scripts/build.py'], check=True)
    print('Preview at http://127.0.0.1:4175/ - refresh to rebuild', flush=True)
    with ThreadingHTTPServer(('127.0.0.1', 4175), Preview) as server:
        server.serve_forever()
