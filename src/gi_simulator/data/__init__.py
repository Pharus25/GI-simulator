"""Data loading API; path utilities can be imported before model initialization."""
from importlib import import_module
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .loader import load_character, load_skill_parameters
    from .constellations import load_constellations

__all__ = ["load_character", "load_skill_parameters", "load_constellations"]


def __getattr__(name):
    if name not in __all__:
        raise AttributeError(f'module {__name__!r} has no attribute {name!r}')
    module = '.constellations' if name == 'load_constellations' else '.loader'
    value = getattr(import_module(module, __name__), name)
    globals()[name] = value
    return value
