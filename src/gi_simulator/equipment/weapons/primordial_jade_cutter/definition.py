"""磐岩结绿：身份、参数语义与机制索引。"""
SOURCE = 'weapon:primordialjadecutter'
KEY = 'primordialjadecutter'
IDENTITY = 11505
PASSIVE_NAME = '护国的无垢之心'

# 上游 r1～r5 values（百分点）：r1 为 20% / 1.2%。
PARAMETER_SEMANTICS = ('hp_percent', 'attack_from_hp')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:primordialjadecutter.hp', 'name': PASSIVE_NAME, 'phase': 'buffs',
     'condition': '常驻', 'effect': '生命值提升；按装备者生命值上限的比例获得攻击力（按不含换算结果的生命值上限，gcsim 同）',
     'implementation': 'gi_simulator.equipment.weapons.primordial_jade_cutter.mechanics:collect_passive_buffs'},
)
