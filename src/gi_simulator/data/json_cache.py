"""Bounded, version-aware JSON snapshots with isolated results for callers."""
from copy import deepcopy
from functools import lru_cache, wraps
import json
import os
from pathlib import Path

_DERIVED_CACHES = []


@lru_cache(maxsize=128)
def _snapshot(path: Path, version: tuple):
    # The version is part of the cache key; errors are never cached.
    return json.loads(path.read_text(encoding='utf-8'))


def read_cached_json(path: Path, *, keys=()):
    """Read a file version once, then copy only the requested JSON subtree.

    Stat on every lookup so ordinary edits and atomic replacements are visible.
    Use the absolute path so different resource directories never share a snapshot.
    Cached mutable objects stay private, including nested lists and dictionaries.
    """
    path = Path(os.path.abspath(path))
    stat = path.stat()
    version = (stat.st_mtime_ns, stat.st_ctime_ns, stat.st_size, stat.st_ino, stat.st_dev)
    value = _snapshot(path, version)
    for key in keys:
        value = value[key]
    return deepcopy(value)


def file_version(path):
    """Identity of one file or directory version; ``None`` when it does not exist (yet)."""
    try:
        stat = os.stat(path)
    except FileNotFoundError:
        return None
    return (os.path.abspath(path), stat.st_mtime_ns, stat.st_ctime_ns, stat.st_size, stat.st_ino, stat.st_dev)


def cached_by_files(paths, *, context=None, maxsize=256):
    """Cache a pure reader per argument set and per version of every file it reads.

    ``paths(*args, **kwargs)`` lists the files (or directories, whose version changes when
    entries are added or removed); ``context`` adds other inputs such as the registration
    that validates the record. Results are deep-copied, errors are never cached, and
    ``clear_data_cache()`` drops every entry.
    """
    def decorate(function):
        @lru_cache(maxsize=maxsize)
        def compute(versions, extra, args, kwargs):
            return function(*args, **dict(kwargs))

        @wraps(function)
        def wrapper(*args, **kwargs):
            versions = tuple(file_version(path) for path in paths(*args, **kwargs))
            extra = context(*args, **kwargs) if context is not None else None
            return deepcopy(compute(versions, extra, args, tuple(sorted(kwargs.items()))))

        wrapper.cache_clear = compute.cache_clear
        _DERIVED_CACHES.append(compute.cache_clear)
        return wrapper
    return decorate


def clear_data_cache():
    """Release cached snapshots, or force reload after edits preserving file metadata."""
    _snapshot.cache_clear()
    for clear in _DERIVED_CACHES:
        clear()
