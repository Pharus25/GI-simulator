"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description, percentages
from .definition import BUFF_DURATION, ICD_DURATION


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 2)
    check_description(
        entry,
        f'承受火元素附着后的{BUFF_DURATION}秒内，攻击力提升{values[0]}，每{ICD_DURATION}秒至多触发一次；'
        f'承受水元素、冰元素、雷元素或草元素附着后的{BUFF_DURATION}秒内，所有元素伤害加成提升{values[1]}，'
        f'每{ICD_DURATION}秒至多触发一次。',
    )
    return parsed
