"""笼钓瓶一心被动参数与描述校验。"""
from ..validation import check_description

# r1 描述：普通攻击、重击或下落攻击命中敌人时，将卷起切落风，造成180%攻击力的范围伤害，并且使攻击力提升15%，持续8秒。该效果每8秒至多触发一次。


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 0:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        '普通攻击、重击或下落攻击命中敌人时，将卷起切落风，造成180%攻击力的范围伤害，'
        '并且使攻击力提升15%，持续8秒。该效果每8秒至多触发一次。',
    )
    return []
