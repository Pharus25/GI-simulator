"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description
from .definition import BUFF_DURATION, MAX_STACKS

# r1 描述：冲刺或替代冲刺的能力消耗的体力降低15%；此外，使用冲刺或替代冲刺的能力后，普通攻击造成的伤害提高，提高数值相当于攻击力的16%，该效果在生效18次或7秒后消失。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        f'冲刺或替代冲刺的能力消耗的体力降低15%；此外，使用冲刺或替代冲刺的能力后，'
        f'普通攻击造成的伤害提高，提高数值相当于攻击力的{values[0]}，'
        f'该效果在生效{MAX_STACKS}次或{BUFF_DURATION}秒后消失。',
    )
    return [_number(value) for value in values]
