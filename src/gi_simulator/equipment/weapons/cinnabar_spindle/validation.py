"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：元素战技造成的伤害值提高，提高数值相当于防御力的40%。该效果每1.5秒最多触发一次，并将在元素战技造成伤害后的0.1秒后清除效果。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, "元素战技造成的伤害值提高，提高数值相当于防御力的{values[0]}。该效果每1.5秒最多触发一次，并将在元素战技造成伤害后的0.1秒后清除效果。".format(values=values))
    return [_number(value) for value in values]  # 百分比以百分点返回，例如 '60%' -> 60.0
