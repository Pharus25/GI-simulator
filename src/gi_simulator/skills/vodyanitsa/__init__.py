"""Vodyanitsa actions are lazy to keep model imports independent of the engine."""
from importlib import import_module


def __getattr__(name):
    return getattr(import_module(f'{__name__}.actions'), name)
