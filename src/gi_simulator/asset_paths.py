"""Locations of downloaded resources, kept outside the installed package."""
import os
from pathlib import Path


def assets_directory() -> Path:
    override = os.environ.get('GI_SIMULATOR_ASSETS')
    if override:
        return Path(override).expanduser().resolve()
    checkout = Path(__file__).resolve().parents[2]
    root = checkout if (checkout / 'pyproject.toml').is_file() else Path.cwd()
    return root / 'assets'


def genshindb_directory() -> Path:
    return assets_directory() / 'genshindb'
