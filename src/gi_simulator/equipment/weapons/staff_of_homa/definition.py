"""护摩之杖：身份、参数语义与机制索引。"""
SOURCE = 'weapon:staffofhoma'
KEY = 'staffofhoma'
IDENTITY = 13501

# 上游 r1～r5 values（百分点）：r1 为 20% / 0.8% / 1%。
PARAMETER_SEMANTICS = ('hp_percent', 'attack_from_hp', 'low_hp_attack_from_hp')
LOW_HP = 50


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:staffofhoma.hp', 'name': '无羁的朱赤之蝶', 'phase': 'buffs',
     'condition': '装备者', 'effect': '生命值提升；按生命值上限获得攻击力，生命值低于 50% 时再按生命值上限获得攻击力',
     'implementation': 'gi_simulator.equipment.weapons.staff_of_homa.mechanics:homa_buffs'},
)
