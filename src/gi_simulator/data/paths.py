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


def _default_assets() -> Path:
    # An installed package has no checkout and follows the working directory.
    return (_checkout(__file__) or Path.cwd()) / 'assets'


def assets_directory() -> Path:
    # Called on every data read: resolve each location once instead of hitting the filesystem.
    override = os.environ.get('GI_SIMULATOR_ASSETS')
    return _resolved(override) if override else _default_assets()


def genshindb_directory() -> Path:
    return assets_directory() / 'genshindb'
