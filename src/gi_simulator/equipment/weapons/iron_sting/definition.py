"""铁蜂刺：身份、参数语义与机制索引。"""
SOURCE = 'weapon:ironsting'
KEY = 'ironsting'
IDENTITY = 11407

# 上游 r1～r5 values：r1 为 6%（每层伤害提升，百分点）。
PARAMETER_SEMANTICS = ('damage_bonus_per_stack',)
DURATION = 6
INTERVAL = 1
MAX_STACKS = 2


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:ironsting.stacks', 'name': '伤害提升', 'phase': 'on_hit / collect',
     'condition': '装备者造成元素伤害，1 秒一次', 'effect': '叠加一层（至多 2 层，6 秒），每层伤害提升',
     'implementation': 'gi_simulator.equipment.weapons.iron_sting.mechanics:gain_stack'},
    {'id': 'weapon:ironsting.expiry', 'name': '效果结束', 'phase': 'expiry',
     'condition': '6 秒内未再次叠加，或限频结束', 'effect': '移除层数或恢复可触发',
     'implementation': 'gi_simulator.equipment.weapons.iron_sting.mechanics:expire_in_place'},
)
