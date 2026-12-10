"""圣显之钥：身份、参数语义与机制索引。"""
SOURCE = 'weapon:keyofkhajnisut'
KEY = 'keyofkhajnisut'
IDENTITY = 11511

# 上游 r1～r5 values：r1 为 20%（生命值）/ 0.12%（每层精通 / 生命值上限）/ 0.2%（队伍精通 / 生命值上限）。
PARAMETER_SEMANTICS = ('hp_percent', 'stack_mastery_hp', 'party_mastery_hp')
STACK_NAME = '宏大诗篇'
DURATION = 20
INTERVAL = .3
MAX_STACKS = 3


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:keyofkhajnisut.hp', 'name': '生命值', 'phase': 'collect', 'condition': '装备即生效',
     'effect': '生命值提升', 'implementation': 'gi_simulator.equipment.weapons.key_of_khaj_nisut.mechanics:collect_passive_buffs'},
    {'id': 'weapon:keyofkhajnisut.stacks', 'name': STACK_NAME, 'phase': 'on_hit',
     'condition': '元素战技命中，0.3 秒一次', 'effect': '叠加一层（至多 3 层，20 秒）：元素精通按生命值上限提升（叠加时计算）',
     'implementation': 'gi_simulator.equipment.weapons.key_of_khaj_nisut.mechanics:gain_stack'},
    {'id': 'weapon:keyofkhajnisut.party', 'name': f'{STACK_NAME}·队伍', 'phase': 'on_hit / collect',
     'condition': '叠加至 3 层或刷新 3 层', 'effect': '全队元素精通按装备者生命值上限提升，持续 20 秒（施加时计算）',
     'implementation': 'gi_simulator.equipment.weapons.key_of_khaj_nisut.mechanics:party_mastery_buffs'},
    {'id': 'weapon:keyofkhajnisut.expiry', 'name': '效果结束', 'phase': 'expiry',
     'condition': '宏大诗篇或队伍效果结束、限频恢复', 'effect': '移除效果',
     'implementation': 'gi_simulator.equipment.weapons.key_of_khaj_nisut.mechanics:expire_in_place'},
)
