"""万世流涌大典：身份、参数语义与机制索引。"""
SOURCE = 'weapon:tomeoftheeternalflow'
KEY = 'tomeoftheeternalflow'
IDENTITY = 14514

# 上游 r1～r5 values：r1 为 16% / 14% / 8（能量）。
PARAMETER_SEMANTICS = ('hp_percent', 'charged_bonus', 'energy')
DURATION = 4
INTERVAL = .3
MAX_STACKS = 3
ENERGY_INTERVAL = 12


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:tomeoftheeternalflow.hp', 'name': '万世的浪涛·生命值', 'phase': 'buffs',
     'condition': '装备者', 'effect': '生命值提升', 'implementation': 'gi_simulator.equipment.weapons.tome_of_the_eternal_flow.mechanics:collect_passive_buffs'},
    {'id': 'weapon:tomeoftheeternalflow.stacks', 'name': '万世的浪涛·叠层', 'phase': 'on_health_events',
     'condition': '装备者在场时当前生命值变化（0.3 秒一次）', 'effect': '重击伤害每层提升，4 秒，至多 3 层；3 层时恢复能量（12 秒一次）',
     'implementation': 'gi_simulator.equipment.weapons.tome_of_the_eternal_flow.mechanics:on_health_events'},
)
