"""Locations of downloaded resources, kept outside the installed package."""
from functools import lru_cache
import os
from pathlib import Path


@lru_cache(maxsize=None)
def _resolved(path: str) -> Path:
    return Path(path).expanduser().resolve()


@lru_cache(maxsize=None)
def _checkout(module_file: str) -> Path | None:
    checkout = Path(module_file).resolve().parents[3]
    return checkout if (checkout / 'pyproject.toml').is_file() else None


@lru_cache(maxsize=None)
def _child(parent: str, name: str) -> Path:
    # The same Path object for the same location, so cache keys built from it hash once.
    return Path(parent) / name


def _default_assets() -> Path:
    # An installed package has no checkout and follows the working directory.
    checkout = _checkout(__file__)
    return _child(str(checkout) if checkout is not None else os.getcwd(), 'assets')


def assets_directory() -> Path:
    # Called on every data read: resolve each location once instead of hitting the filesystem.
    override = os.environ.get('GI_SIMULATOR_ASSETS')
    return _resolved(override) if override else _default_assets()


def genshindb_directory() -> Path:
    return _child(str(assets_directory()), 'genshindb')
