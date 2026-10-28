"""Escoffier skill entry points and constellation effects."""
from importlib import import_module


def __getattr__(name):
    actions = import_module(f"{__name__}.actions")
    return getattr(actions, name)
