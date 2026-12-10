"""Checks against the upstream equipment record."""
import re
from ..validation import check_description
from .definition import STACK_NAME, MAX_STACKS, STACK_DURATION, STACK_INTERVAL, ENERGY_INTERVAL


def validate_passive(entry, rank):
    values = entry['values']
    if (not isinstance(values, list) or len(values) != 3
            or not all(re.fullmatch(r'\d+(?:\.\d+)?%', v) for v in values[:2])
            or not re.fullmatch(r'\d+(?:\.\d+)?', values[2])):
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        f'装备者的元素战技命中敌人时，获得「{STACK_NAME}」：攻击力提升{values[0]}，持续{STACK_DURATION}秒，'
        f'至多叠加{MAX_STACKS}层，每{STACK_INTERVAL}秒至多触发一次，每层持续时间独立计算；'
        f'持有{MAX_STACKS}层时，装备者造成的星烁反应伤害的暴击伤害提升{values[1]}，'
        f'且触发星烁反应或造成星烁反应伤害时，还会使装备者恢复{values[2]}点元素能量。'
        f'上述恢复元素能量的效果每{ENERGY_INTERVAL}秒至多触发一次。装备者处于队伍后台时，依然能触发上述效果。',
    )
    return [float(values[0][:-1]), float(values[1][:-1]), float(values[2])]
