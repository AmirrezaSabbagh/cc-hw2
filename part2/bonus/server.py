"""Redis queue and Prometheus instrumentation (bonus-only dependencies)."""
import json
import os
import time
from urllib.parse import urlsplit
from http.server import BaseHTTPRequestHandler
from prometheus_client import Counter, Gauge, Histogram, generate_latest, CONTENT_TYPE_LATEST
from redis import Redis
from redis.exceptions import RedisError
from app.queue import clean_name
from app.server import Server

DB = Redis(host=os.getenv('DB_HOST', 'db'), port=int(os.getenv('DB_PORT', '6379')),
           password=os.getenv('DB_PASSWORD') or None, decode_responses=True,
           socket_connect_timeout=2, socket_timeout=2)
KEY = 'lab:queue'
REQUESTS = Counter('http_requests_total', 'HTTP requests', ['method', 'route', 'status'])
DURATION = Histogram('http_request_duration_seconds', 'HTTP latency', ['method', 'route'],
                     buckets=(.005, .01, .025, .05, .1, .25, .5, 1, 2.5, 5, 10))
ERRORS = Counter('http_errors_total', 'HTTP errors', ['status'])
DB_TIME = Histogram('db_operation_duration_seconds', 'Redis latency', ['operation'])
LENGTH = Gauge('queue_length', 'Shared Redis list length')
DB_UP = Gauge('queue_db_up', 'Redis accessible from app')


def db_call(operation, *args):
    with DB_TIME.labels(operation).time():
        try:
            value = getattr(DB, operation)(*args)
            DB_UP.set(1)
            return value
        except RedisError:
            DB_UP.set(0)
            raise


def join(name):
    return db_call('rpush', KEY, clean_name(name))


def take():
    name = db_call('lpop', KEY)
    if name is None:
        raise LookupError('empty')
    return name


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, value, content_type='text/plain; charset=utf-8'):
        self.status = status
        data = value if isinstance(value, bytes) else str(value).encode()
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self.handle_request()

    def do_POST(self):
        self.handle_request()

    def handle_request(self):
        route = urlsplit(self.path).path
        label = route if route in {'/health', '/join', '/next', '/metrics'} else 'unknown'
        start = time.perf_counter()
        self.status = 500
        try:
            if self.command == 'GET' and route == '/health':
                db_call('ping')
                self.reply(200, 'ok')
            elif self.command == 'GET' and route == '/metrics':
                try:
                    LENGTH.set(db_call('llen', KEY))
                except RedisError:
                    LENGTH.set(float('nan'))
                self.reply(200, generate_latest(), CONTENT_TYPE_LATEST)
            elif self.command == 'POST' and route == '/join':
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 < length <= 8192:
                    raise ValueError('invalid body')
                data = json.loads(self.rfile.read(length))
                if not isinstance(data, dict):
                    raise ValueError('invalid body')
                self.reply(200, join(data.get('name')))
            elif self.command == 'POST' and route == '/next':
                self.reply(200, take())
            else:
                self.reply(404, 'not found')
        except (ValueError, UnicodeError):
            self.reply(400, 'invalid name')
        except LookupError:
            self.reply(404, 'empty')
        except RedisError:
            self.reply(503, 'database unavailable')
        finally:
            REQUESTS.labels(self.command, label, str(self.status)).inc()
            DURATION.labels(self.command, label).observe(time.perf_counter() - start)
            if self.status >= 400:
                ERRORS.labels(str(self.status)).inc()


if __name__ == '__main__':
    with Server(('0.0.0.0', int(os.getenv('PORT', '8000'))), Handler) as server:
        server.serve_forever()
