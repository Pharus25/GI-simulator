"""Furina skills, state models, and effects.

Load action definitions on demand so importing models does not load the engine.
"""
from importlib import import_module


def __getattr__(name):
    actions = import_module(f"{__name__}.actions")
    return getattr(actions, name)
