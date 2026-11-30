"""Plain-text HTTP API, backed by the file queue by default."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from app.queue import join, take


class Server(ThreadingHTTPServer):
    request_queue_size = 512
    daemon_threads = True


def serve(host: str, port: int, data_dir: str) -> None:
    path = Path(data_dir) / 'queue.txt'

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, text):
            payload = str(text).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', 'text/plain; charset=utf-8')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self):
            if urlsplit(self.path).path == '/health':
                self.reply(200, 'ok')
            else:
                self.reply(404, 'not found')

        def do_POST(self):
            route = urlsplit(self.path).path
            try:
                if route == '/join':
                    length = int(self.headers.get('Content-Length', '0'))
                    if not 0 < length <= 8192:
                        raise ValueError('invalid body')
                    data = json.loads(self.rfile.read(length))
                    if not isinstance(data, dict):
                        raise ValueError('invalid body')
                    self.reply(200, join(path, data.get('name')))
                elif route == '/next':
                    self.reply(200, take(path))
                else:
                    self.reply(404, 'not found')
            except (ValueError, UnicodeError):
                self.reply(400, 'invalid name')
            except LookupError:
                self.reply(404, 'empty')
            except OSError:
                self.reply(500, 'storage error')

    with Server((host, port), Handler) as server:
        server.serve_forever()


def main():
    serve('0.0.0.0', int(os.environ.get('PORT', '8000')), os.environ.get('DATA_DIR', '/data'))


if __name__ == '__main__':
    main()
