"""Checks against the upstream equipment record."""
from .definition import effect_1pc


def validate_record(key, data):
    if data['effect1Pc'] != effect_1pc(key) or set(data) & {'effect2Pc', 'effect4Pc'}:
        raise ValueError('Artifact description changed; review calculation rules')
