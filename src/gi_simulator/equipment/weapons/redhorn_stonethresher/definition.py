"""赤角石溃杵：身份、参数语义与机制索引。"""
SOURCE = 'weapon:redhornstonethresher'
KEY = 'redhornstonethresher'
IDENTITY = 12510
PASSIVE_NAME = '御伽大王御伽话'

# 上游 r1～r5 values（百分点）：r1 为 28% / 40%。
PARAMETER_SEMANTICS = ('defense_percent', 'normal_charged_flat_from_defense')
DAMAGE_TYPES = ('normal', 'charged')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': 'weapon:redhornstonethresher.defense',
        'name': f'{PASSIVE_NAME}·防御力',
        'phase': 'buffs',
        'condition': '常驻',
        'effect': '装备者的防御力按精炼提升',
        'implementation': 'gi_simulator.equipment.weapons.redhorn_stonethresher.mechanics:collect_passive_buffs',
    },
    {
        'id': 'weapon:redhornstonethresher.normal_charged_damage',
        'name': f'{PASSIVE_NAME}·普攻重击基础伤害',
        'phase': 'hit',
        'condition': '装备者的普通攻击或重击命中敌人',
        'effect': '按命中时装备者防御力的精炼比例提高本次攻击的基础伤害值',
        'implementation': 'gi_simulator.equipment.weapons.redhorn_stonethresher.mechanics:normal_charged_hit',
    },
)
