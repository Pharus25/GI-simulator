"""Process-wide JSON and derived-data caches that hand out shared read-only values.

Game data does not change while a simulation runs, so each file is parsed once and every
caller receives the same object. Values are frozen when they enter a cache: changing them
raises ``TypeError`` instead of silently corrupting later reads, and ``copy.deepcopy``
returns ordinary mutable ``dict`` / ``list`` copies. Call ``clear_data_cache()`` after
replacing files on disk (``scripts/update_game_data.py`` does this).
"""
from copy import deepcopy
from functools import lru_cache, wraps
import json
import os
from pathlib import Path

from .paths import genshindb_directory

_DERIVED_CACHES = []


def _read_only(self, *args, **kwargs):
    raise TypeError('Cached game data is shared and read-only; use copy.deepcopy() before changing it')


class FrozenDict(dict):
    __slots__ = ()
    __setitem__ = __delitem__ = __ior__ = clear = pop = popitem = setdefault = update = _read_only

    def __copy__(self):
        return dict(self)

    def __deepcopy__(self, memo):
        return {key: deepcopy(value, memo) for key, value in self.items()}

    def __reduce__(self):
        return dict, (dict(self),)


class FrozenList(list):
    __slots__ = ()
    __setitem__ = __delitem__ = __iadd__ = __imul__ = _read_only
    append = extend = insert = pop = remove = clear = sort = reverse = _read_only

    def __copy__(self):
        return list(self)

    def __deepcopy__(self, memo):
        return [deepcopy(value, memo) for value in self]

    def __reduce__(self):
        return list, (list(self),)


def freeze(value):
    """Recursively wrap JSON-like containers; other objects are returned unchanged."""
    if isinstance(value, dict) and not isinstance(value, FrozenDict):
        return FrozenDict((key, freeze(item)) for key, item in value.items())
    if isinstance(value, list) and not isinstance(value, FrozenList):
        return FrozenList(freeze(item) for item in value)
    if type(value) is tuple:
        return tuple(freeze(item) for item in value)
    return value


@lru_cache(maxsize=None)
def _snapshot(path: str):
    # Errors are never cached, so a missing or broken file is retried on the next read.
    return freeze(json.loads(Path(path).read_text(encoding='utf-8')))


def read_cached_json(path: Path, *, keys=()):
    """Parse a file once per process and return the requested shared, read-only subtree."""
    value = _snapshot(os.path.abspath(path))
    for key in keys:
        value = value[key]
    return value


def cached_data(*, context=None, maxsize=256):
    """Cache a pure reader per argument set and resource root; results are frozen and shared.

    ``context`` adds other inputs, such as the registration that validates the record.
    Errors are never cached, and ``clear_data_cache()`` drops every entry.
    """
    def decorate(function):
        @lru_cache(maxsize=maxsize)
        def compute(root, extra, args, kwargs):
            return freeze(function(*args, **dict(kwargs)))

        @wraps(function)
        def wrapper(*args, **kwargs):
            extra = context(*args, **kwargs) if context is not None else None
            return compute(genshindb_directory(), extra, args, tuple(sorted(kwargs.items())))

        wrapper.cache_clear = compute.cache_clear
        _DERIVED_CACHES.append(compute.cache_clear)
        return wrapper
    return decorate


def clear_data_cache():
    """Release cached data, e.g. after the files on disk were replaced."""
    _snapshot.cache_clear()
    for clear in _DERIVED_CACHES:
        clear()
