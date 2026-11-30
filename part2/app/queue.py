"""File queue, initial intentionally unlocked implementation."""
from pathlib import Path
import time


def clean_name(name: str) -> str:
    if not isinstance(name, str) or any(c in name for c in '\n\r\v\f\x1c\x1d\x1e\x85\u2028\u2029'):
        raise ValueError('invalid name')
    name = name.strip()
    if not name or len(name) > 40:
        raise ValueError('invalid name')
    return name


def read_names(path):
    return path.read_text(encoding='utf-8').splitlines() if path.exists() else []


def join(path, name):
    name = clean_name(name)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    names = read_names(path)
    time.sleep(0.02)  # Deliberate race demonstration only.
    names.append(name)
    path.write_text(''.join(n + '\n' for n in names), encoding='utf-8')
    return len(names)


def take(path):
    path = Path(path)
    names = read_names(path)
    if not names:
        raise LookupError('empty')
    first = names.pop(0)
    path.write_text(''.join(n + '\n' for n in names), encoding='utf-8')
    return first
