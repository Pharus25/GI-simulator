"""Checks against the upstream equipment record."""
from .definition import EFFECT_2PC, EFFECT_4PC

ARTIFACT_RULES_READY = True


def validate_record(data):
    if (data['effect2Pc'], data['effect4Pc']) != (EFFECT_2PC, EFFECT_4PC):
        raise ValueError('Artifact description changed; review calculation rules')
    if not ARTIFACT_RULES_READY:
        raise NotImplementedError('TODO: fill ARTIFACT_RULES / MECHANISMS, then set ARTIFACT_RULES_READY = True')
