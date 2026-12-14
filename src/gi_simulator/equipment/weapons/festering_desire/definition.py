"""腐殖之剑：身份、参数语义与机制索引。"""
SOURCE = 'weapon:festeringdesire'
KEY = 'festeringdesire'
IDENTITY = 11413
PASSIVE_NAME = '无尽的渴慕'

# 上游 r1～r5 values（百分点）：r1 为 16% / 6%。
PARAMETER_SEMANTICS = ('skill_damage_bonus', 'skill_crit_rate')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': 'weapon:festeringdesire.skill',
        'name': PASSIVE_NAME,
        'phase': 'buffs',
        'condition': '装备者的元素战技伤害',
        'effect': '伤害与暴击率按精炼提升',
        'snapshot': 'live',
        'implementation': 'gi_simulator.equipment.weapons.festering_desire.mechanics:skill_buffs',
    },
)
