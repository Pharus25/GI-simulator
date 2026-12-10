"""Checks against the upstream equipment record."""
from .definition import EFFECT_2PC, EFFECT_4PC


def validate_record(data):
    if (data['effect2Pc'], data['effect4Pc']) != (EFFECT_2PC, EFFECT_4PC):
        raise ValueError('Artifact description changed; review calculation rules')
