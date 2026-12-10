"""超越之匙：身份、参数语义与机制索引。"""
SOURCE = 'weapon:ateaspoonoftranscendence'
KEY = 'ateaspoonoftranscendence'
IDENTITY = 12516

# 上游 r1～r5 values 的顺序（百分点）：r1 为 28% / 16%。
PARAMETER_SEMANTICS = ('attack_percent', 'stellar_bonus_per_stack')

TRANSCENDENCE_NAME = '超越'
STACK_DURATION = 5
MAX_STACKS = 3
STACK_INTERVAL = 0.2
# 各层共用持续时间：再次叠层时刷新，到期后层数清零（gcsim 同）。

STACKS_KEY = 'teaspoon.stacks'
ICD_KEY = 'teaspoon.icd'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:ateaspoonoftranscendence.attack', 'name': '攻击力提升', 'phase': 'collect',
     'condition': '装备即生效', 'effect': '攻击力按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.teaspoon_of_transcendence.mechanics:collect_passive_buffs'},
    {'id': 'weapon:ateaspoonoftranscendence.stack', 'name': TRANSCENDENCE_NAME, 'phase': 'hit',
     'condition': '装备者的重击命中敌人，每 0.2 秒至多一次', 'effect': '获得一层超越，持续五秒（刷新），至多三层',
     'implementation': 'gi_simulator.equipment.weapons.teaspoon_of_transcendence.mechanics:gain_stack'},
    {'id': 'weapon:ateaspoonoftranscendence.stellar', 'name': f'{TRANSCENDENCE_NAME}·星反应增伤', 'phase': 'prepare_reaction_damage',
     'condition': '拥有超越', 'effect': '装备者造成的星超导与星扩散反应伤害每层按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.teaspoon_of_transcendence.mechanics:stellar_modifiers'},
    {'id': 'weapon:ateaspoonoftranscendence.expiry', 'name': '效果结束', 'phase': 'expiry',
     'condition': '超越五秒或叠层间隔结束', 'effect': '清除层数或恢复可叠层',
     'implementation': 'gi_simulator.equipment.weapons.teaspoon_of_transcendence.mechanics:expire_teaspoon'},
)
