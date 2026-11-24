"""Checks against the upstream equipment record."""
from ..validation import percentages, check_description
from .definition import USES, DURATION, INTERVAL


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 2)
    check_description(entry, f'暴击率提升{values[0]}；普通攻击造成元素伤害后，获得「裁叶」效果：普通攻击和元素战技造成的伤害提高，'
                             f'提高值相当于元素精通的{values[1]}。该效果在生效{USES}次或{DURATION}秒后消失，'
                             f'每{INTERVAL}秒至多获得一次「裁叶」效果。')
    return parsed
