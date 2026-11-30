"""Run against the disposable bonus stack with an empty queue."""
from http.client import HTTPConnection
import json
import os
import subprocess
import sys

PORT = int(os.getenv('APP_PORT', '8000'))


def request(method, route, payload=None):
    conn = HTTPConnection('localhost', PORT, timeout=10)
    conn.request(method, route, None if payload is None else json.dumps(payload),
                 {'Content-Type': 'application/json'})
    r = conn.getresponse()
    result = r.status, r.read().decode()
    conn.close()
    return result


assert request('GET', '/health') == (200, 'ok')
assert request('POST', '/next') == (404, 'empty')
assert request('POST', '/join', {'name': ' '})[0] == 400
assert request('POST', '/join', {'name': '  Ali '}) == (200, '1')
assert request('POST', '/join', {'name': 'Sara'}) == (200, '2')
assert request('POST', '/next') == (200, 'Ali')
assert request('POST', '/next') == (200, 'Sara')
assert request('POST', '/next') == (404, 'empty')
for script in ('concurrent_join.py', 'concurrent_next.py'):
    args = [sys.executable, 'tools/' + script, '--url', f'http://localhost:{PORT}']
    if script == 'concurrent_join.py':
        args.append('--drain')
    subprocess.run(args, check=True)
print('Bonus API and concurrency checks passed')
