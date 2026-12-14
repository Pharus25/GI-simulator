"""试作古华被动参数与描述校验。"""
from ..validation import check_description
from .definition import COOLDOWN, PROBABILITY_PERCENT

# r1 描述：普通攻击和重击命中时，有50%的概率对小范围内的敌人造成240%攻击力的额外伤害。该效果每15秒只能触发一次。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        f'普通攻击和重击命中时，有{PROBABILITY_PERCENT}%的概率对小范围内的敌人造成{values[0]}攻击力的额外伤害。'
        f'该效果每{COOLDOWN}秒只能触发一次。',
    )
    return [_number(value) for value in values]  # 百分比以百分点返回，例如 '240%' -> 240.0
