"""Checks against the upstream equipment record."""
EXPECTED = (
    '元素战技造成的伤害提升20%。',
    '元素战技造成的伤害提升25%；此外，处于队伍后台时，元素战技造成的伤害还将进一步提升25%，该效果将在登场后2秒移除。',
)


def validate_record(data):
    if (data['effect2Pc'], data['effect4Pc']) != EXPECTED:
        raise ValueError('Artifact description changed; review calculation rules')
