"""Bounded, version-aware JSON snapshots with isolated results for callers."""
from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path


@lru_cache(maxsize=128)
def _snapshot(path: Path, version: tuple):
    # The version is part of the cache key; errors are never cached.
    return json.loads(path.read_text(encoding='utf-8'))


def read_cached_json(path: Path, *, keys=()):
    """Read a file version once, then copy only the requested JSON subtree.

    Stat on every lookup so ordinary edits and atomic replacements are visible.
    Resolve the full path so different resource directories never share a snapshot.
    Cached mutable objects stay private, including nested lists and dictionaries.
    """
    path = path.resolve()
    stat = path.stat()
    version = (stat.st_mtime_ns, stat.st_ctime_ns, stat.st_size, stat.st_ino, stat.st_dev)
    value = _snapshot(path, version)
    for key in keys:
        value = value[key]
    return deepcopy(value)


def clear_data_cache():
    """Release cached snapshots, or force reload after edits preserving file metadata."""
    _snapshot.cache_clear()
