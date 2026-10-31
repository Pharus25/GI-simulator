"""Shared primitive checks for weapon-owned passive rules."""
import re


def percentages(values, count):
    if not isinstance(values, list) or len(values) != count or any(
            not isinstance(v, str) or not re.fullmatch(r'\d+(?:\.\d+)?%', v) for v in values):
        raise ValueError(f'Expected {count} refinement percentages')
    return [float(v[:-1]) for v in values]


def check_description(entry, expected):
    if entry['description'] != expected:
        raise ValueError('Weapon passive description changed; review calculation rules')
