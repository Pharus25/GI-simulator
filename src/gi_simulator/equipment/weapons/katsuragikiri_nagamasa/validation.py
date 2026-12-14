"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description
from .definition import ENERGY_DRAIN

# r1 描述：元素战技造成的伤害提升6%。元素战技命中后，角色流失3点元素能量，并在此后的6秒内，每2秒恢复3点元素能量。该效果每10秒至多触发一次，角色处于队伍后台也能触发。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        (
            f"元素战技造成的伤害提升{{values[0]}}。元素战技命中后，角色流失{ENERGY_DRAIN}点元素能量，"
            "并在此后的6秒内，每2秒恢复{values[1]}点元素能量。该效果每10秒至多触发一次，角色处于队伍后台也能触发。"
        ).format(values=values),
    )
    return [_number(value) for value in values]  # 百分比以百分点返回，例如 '60%' -> 60.0
