"""天空之刃：身份、参数语义与机制索引。"""
SOURCE = 'weapon:skywardblade'
KEY = 'skywardblade'
IDENTITY = 11502
PASSIVE_NAME = '穿刺高天的利齿'
BUFF_NAME = '破空之势'

# 上游 r1～r5 values（百分点）：r1 为 4% / 10% / 10% / 20%。
PARAMETER_SEMANTICS = ('crit_rate', 'movement_speed', 'attack_speed', 'extra_damage')

BUFF_DURATION = 12
WINDOW_KEY = 'skywardblade.window'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:skywardblade.crit', 'name': f'{PASSIVE_NAME}·暴击率', 'phase': 'buffs',
     'condition': '常驻', 'effect': '暴击率按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.skyward_blade.mechanics:collect_passive_buffs'},
    {'id': 'weapon:skywardblade.window', 'name': BUFF_NAME, 'phase': 'cast',
     'condition': '装备者在场时施放元素爆发', 'effect': '获得十二秒破空之势（不模拟移动速度提升）',
     'implementation': 'gi_simulator.equipment.weapons.skyward_blade.mechanics:open_window'},
    {'id': 'weapon:skywardblade.attack_speed', 'name': f'{BUFF_NAME}·攻速', 'phase': 'battle',
     'condition': '按帧战斗中，破空之势期间', 'effect': '装备者普通攻击速度按精炼提升（gcsim 同）',
     'implementation': 'gi_simulator.equipment.weapons.skyward_blade.battle:attack_speed'},
    {'id': 'weapon:skywardblade.extra_damage', 'name': f'{BUFF_NAME}·额外伤害', 'phase': 'battle',
     'condition': '按帧战斗中，破空之势期间装备者的普通攻击或重击命中', 'effect': '一帧后额外造成攻击力按精炼比例的物理伤害（gcsim 同，无冷却）',
     'implementation': 'gi_simulator.equipment.weapons.skyward_blade.battle:resolved'},
    {'id': 'weapon:skywardblade.expiry', 'name': f'{BUFF_NAME}结束', 'phase': 'expiry',
     'condition': '十二秒结束', 'effect': '破空之势结束',
     'implementation': 'gi_simulator.equipment.weapons.skyward_blade.mechanics:expire_skyward_blade'},
)
