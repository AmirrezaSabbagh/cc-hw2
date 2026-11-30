"""Run against an empty disposable queue; check parallel pops exactly once."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

p = argparse.ArgumentParser()
p.add_argument('--url', default='http://localhost:8000')
p.add_argument('--count', type=int, default=200)
a = p.parse_args()


def post(route, payload=None):
    body = b'' if payload is None else json.dumps(payload).encode()
    req = Request(a.url.rstrip('/') + route, data=body, method='POST',
                  headers={'Content-Type': 'application/json'})
    try:
        with urlopen(req, timeout=60) as r:
            return r.status, r.read().decode()
    except HTTPError as e:
        return e.code, e.read().decode()
    except (URLError, OSError) as e:
        return 0, str(e)


names = [f'next-{i:03d}' for i in range(a.count)]
for i, name in enumerate(names, 1):
    assert post('/join', {'name': name}) == (200, str(i)), 'queue must be empty'
with ThreadPoolExecutor(max_workers=min(200, a.count)) as pool:
    results = list(pool.map(lambda _: post('/next'), names))
actual = Counter(v for s, v in results if s == 200)
final = post('/next')
report = {'sent': a.count, 'taken': sum(actual.values()),
          'missing': list((Counter(names) - actual).elements()),
          'extra': list((actual - Counter(names)).elements()),
          'errors': [r for r in results if r[0] != 200], 'final': final}
report['passed'] = actual == Counter(names) and not report['errors'] and final == (404, 'empty')
print(json.dumps(report, indent=2))
raise SystemExit(0 if report['passed'] else 1)
