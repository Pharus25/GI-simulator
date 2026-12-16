"""白缨枪：身份、参数语义与机制索引。"""
SOURCE = 'weapon:whitetassel'
KEY = 'whitetassel'
IDENTITY = 13301
PASSIVE_NAME = '锐利'

# 上游 r1～r5 values（百分点）：r1 为 24%（普通攻击伤害提升）。
PARAMETER_SEMANTICS = ('normal_damage_bonus',)


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.damage_bonus',
        'name': PASSIVE_NAME,
        'phase': 'buffs',
        'condition': '装备者的普通攻击伤害（不限在场）',
        'effect': '普通攻击伤害提升 24%/30%/36%/42%/48%',
        'snapshot': 'live',
        'implementation': 'gi_simulator.equipment.weapons.white_tassel.mechanics:collect_passive_buffs',
    },
)
