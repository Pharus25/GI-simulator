"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description
from .definition import MAX_STACKS, STACK_DURATION

# r1 描述：施放元素战技后的12秒内，元素精通提升52点。该效果至多叠加2层，每层持续时间独立计算。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        f'施放元素战技后的{STACK_DURATION}秒内，元素精通提升{values[0]}点。'
        f'该效果至多叠加{MAX_STACKS}层，每层持续时间独立计算。',
    )
    return [_number(value) for value in values]
