"""Local Linux experiment: 3 independent processes, same directory, no Docker/proxy."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from pathlib import Path
import json
import tempfile
from app.queue import join, take


def put(arg):
    path, name = arg
    return join(path, name)


def pop(path):
    try:
        return take(path)
    except LookupError:
        return None


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / 'queue.txt'
        names = [f'student-{i:03d}' for i in range(200)]
        with ProcessPoolExecutor(max_workers=3) as pool:
            tickets = list(pool.map(put, [(path, name) for name in names]))
            stored = path.read_text().splitlines()
            taken = list(pool.map(pop, [path] * 200))
        report = {'processes': 3, 'successful_joins': len(tickets), 'unique_tickets': len(set(tickets)),
                  'stored': len(stored), 'missing_names': len(Counter(names)-Counter(stored)),
                  'taken': sum(n is not None for n in taken),
                  'unique_taken': len(set(n for n in taken if n is not None)),
                  'final_empty': pop(path) is None,
                  'passed': set(tickets) == set(range(1,201)) and Counter(taken) == Counter(names)}
        print(json.dumps(report, indent=2))
