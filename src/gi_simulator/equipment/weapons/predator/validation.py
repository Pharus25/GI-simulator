"""Checks against the upstream equipment record (generated from r1)."""
from ..validation import check_description

# r1 描述：仅在以下平台生效：\n"PlayStation®"\n对敌人造成冰元素伤害后，普通攻击与重击造成的伤害提高10%，该效果持续6秒，至多叠加2次；此外，埃洛伊装备掠食者时，攻击力提升66点。


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or values:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        '仅在以下平台生效：\n"PlayStation®"\n'
        '对敌人造成冰元素伤害后，普通攻击与重击造成的伤害提高10%，该效果持续6秒，至多叠加2次；'
        '此外，埃洛伊装备掠食者时，攻击力提升66点。',
    )
    return []
