"""波乱月白经津：身份、参数语义与机制索引。"""
SOURCE = 'weapon:harangeppakufutsu'
KEY = 'harangeppakufutsu'
IDENTITY = 11510
PASSIVE_NAME = '白刃流转'
WAVESPIKE_NAME = '波穗'
RIPPING_NAME = '波乱'

# 上游 r1～r5 values（百分点）：r1 为 12% / 20%（所有元素伤害加成、每层波乱的普通攻击增伤）。
PARAMETER_SEMANTICS = ('elemental_bonus', 'normal_bonus_per_stack')

MAX_WAVESPIKE = 2
WAVESPIKE_INTERVAL = 0.3
RIPPING_DURATION = 8
# gcsim：任意队员施放元素战技时，装备者不在场则获得一层波穗（0.3 秒一次）；装备者在场施放元素战技且有波穗时，
# 消耗全部波穗获得波乱（覆盖正在生效的波乱）。施放即生效，本次战技之后的普攻受益。
ICD_KEY = 'haran.wavespike_icd'
RIPPING_KEY = 'haran.ripping'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:harangeppakufutsu.elemental', 'name': PASSIVE_NAME, 'phase': 'buffs',
     'condition': '常驻', 'effect': '所有元素伤害加成按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.haran_geppaku_futsu.mechanics:collect_passive_buffs'},
    {'id': 'weapon:harangeppakufutsu.wavespike', 'name': WAVESPIKE_NAME, 'phase': 'cast',
     'condition': '装备者不在场时队伍中的角色施放元素战技（每 0.3 秒至多一次）', 'effect': '获得一层波穗，至多两层',
     'implementation': 'gi_simulator.equipment.weapons.haran_geppaku_futsu.mechanics:observe_cast'},
    {'id': 'weapon:harangeppakufutsu.ripping', 'name': RIPPING_NAME, 'phase': 'cast',
     'condition': '装备者在场施放元素战技且有波穗', 'effect': '消耗全部波穗，八秒内普通攻击伤害每层按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.haran_geppaku_futsu.mechanics:observe_cast'},
    {'id': 'weapon:harangeppakufutsu.expiry', 'name': '效果结束', 'phase': 'expiry',
     'condition': '波乱八秒或波穗间隔结束', 'effect': '清除波乱或恢复可获得波穗',
     'implementation': 'gi_simulator.equipment.weapons.haran_geppaku_futsu.mechanics:expire_haran'},
)
