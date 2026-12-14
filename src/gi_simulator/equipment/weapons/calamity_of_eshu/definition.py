"""厄水之祸：身份、参数语义与机制索引。"""
SOURCE = 'weapon:calamityofeshu'
KEY = 'calamityofeshu'
IDENTITY = 11432

PARAMETER_SEMANTICS = ('normal_charged_damage_bonus', 'normal_charged_crit_rate')
PASSIVE_NAME = '弥漫的边界'
DAMAGE_TYPES = ('normal', 'charged')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.shielded_bonus',
        'name': PASSIVE_NAME,
        'phase': 'hit_buffs',
        'snapshot': 'live',
        'condition': '装备者在场且处于护盾庇护下时，造成普通攻击或重击伤害',
        'effect': '普通攻击和重击造成的伤害提升、暴击率提升',
        'implementation': 'gi_simulator.equipment.weapons.calamity_of_eshu.mechanics:hit_shielded_buffs',
    },
)
