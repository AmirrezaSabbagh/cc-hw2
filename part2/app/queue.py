"""FIFO file queue protected across threads and processes on Linux."""
from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import tempfile


def clean_name(name: str) -> str:
    if not isinstance(name, str) or any(c in name for c in '\n\r\v\f\x1c\x1d\x1e\x85\u2028\u2029'):
        raise ValueError('invalid name')
    name = name.strip()
    if not name or len(name) > 40:
        raise ValueError('invalid name')
    return name


@contextmanager
def locked(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    # Stable inode: never replace or remove this file while running.
    with path.with_suffix('.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


def read_names(path):
    return path.read_text(encoding='utf-8').splitlines() if path.exists() else []


def replace_names(path, names):
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                         delete=False) as file:
            tmp = Path(file.name)
            file.writelines(n + '\n' for n in names)
            file.flush()
            os.fsync(file.fileno())
        os.replace(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def join(path, name):
    name = clean_name(name)  # Validate before touching disk.
    path = Path(path)
    with locked(path):
        names = read_names(path)
        names.append(name)
        replace_names(path, names)
        return len(names)


def take(path):
    path = Path(path)
    with locked(path):
        names = read_names(path)
        if not names:
            raise LookupError('empty')
        first = names.pop(0)
        replace_names(path, names)
        return first
