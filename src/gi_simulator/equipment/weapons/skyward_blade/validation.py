"""Checks against the upstream equipment record."""
from ..validation import percentages, check_description
from .definition import BUFF_NAME, BUFF_DURATION


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 4)
    check_description(entry, f'暴击率提升{values[0]}；施放元素爆发时，获得{BUFF_NAME}：移动速度提升{values[1]}，'
                             f'攻击速度提升{values[2]}，普通攻击与重击命中时，额外造成{values[3]}攻击力的伤害，'
                             f'持续{BUFF_DURATION}秒。')
    return parsed
