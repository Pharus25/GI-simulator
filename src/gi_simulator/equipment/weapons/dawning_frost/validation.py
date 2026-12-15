"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：重击命中敌人后的10秒内，元素精通提升72点；元素战技命中敌人后的10秒内，元素精通提升48点。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, "重击命中敌人后的10秒内，元素精通提升{values[0]}点；元素战技命中敌人后的10秒内，元素精通提升{values[1]}点。".format(values=values))
    return [_number(value) for value in values]  # 百分比以百分点返回，例如 '60%' -> 60.0
