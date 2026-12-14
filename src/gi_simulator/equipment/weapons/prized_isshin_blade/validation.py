"""「一心传」名刀被动参数与描述校验。"""
from ..validation import check_description


def validate_passive_with_heal(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 0:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        '普通攻击、重击或下落攻击命中敌人时，将释放祟灵，造成180%攻击力的范围伤害，'
        '并且恢复等同于攻击力100%的生命值。该效果每8秒至多触发一次；装备该武器的角色造成的伤害降低50%。',
    )
    return []


def validate_passive_no_heal(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 0:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        '普通攻击、重击或下落攻击命中敌人时，将释放祟灵，造成180%攻击力的范围伤害。'
        '该效果每8秒最多触发一次；装备该武器的角色造成的伤害降低50%。',
    )
    return []
