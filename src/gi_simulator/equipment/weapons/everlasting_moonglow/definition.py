"""不灭月华：身份、参数语义与机制索引。"""
SOURCE = 'weapon:everlastingmoonglow'
KEY = 'everlastingmoonglow'
IDENTITY = 14506
PASSIVE_NAME = '白夜皓月'

# 上游 r1～r5 values（百分点）：r1 为 10% / 1%。
PARAMETER_SEMANTICS = ('healing_bonus', 'normal_hp_ratio')

# 描述中的固定数值：施放元素爆发后 12 秒内，普攻命中恢复 0.6 点能量，每 0.1 秒至多一次。
WINDOW_DURATION = 12
ENERGY = 0.6
ENERGY_INTERVAL = 0.1
WINDOW_KEY = 'everlastingmoonglow.window'
ICD_KEY = 'everlastingmoonglow.icd'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:everlastingmoonglow.healing_bonus', 'name': f'{PASSIVE_NAME}·治疗加成', 'phase': 'buffs',
     'condition': '常驻', 'effect': '治疗加成按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.everlasting_moonglow.mechanics:collect_passive_buffs'},
    {'id': 'weapon:everlastingmoonglow.normal_damage', 'name': f'{PASSIVE_NAME}·普攻伤害', 'phase': 'hit',
     'condition': '装备者的普通攻击伤害', 'effect': '追加装备者生命值上限按精炼比例的基础伤害',
     'implementation': 'gi_simulator.equipment.weapons.everlasting_moonglow.mechanics:normal_hit'},
    {'id': 'weapon:everlastingmoonglow.window', 'name': f'{PASSIVE_NAME}·施放爆发', 'phase': 'cast',
     'condition': '装备者施放元素爆发', 'effect': '十二秒内普通攻击命中可恢复元素能量',
     'implementation': 'gi_simulator.equipment.weapons.everlasting_moonglow.mechanics:open_window'},
    {'id': 'weapon:everlastingmoonglow.energy', 'name': f'{PASSIVE_NAME}·恢复能量', 'phase': 'hit',
     'condition': '窗口内装备者的普通攻击命中敌人（每 0.1 秒至多一次）', 'effect': '恢复零点六点元素能量',
     'implementation': 'gi_simulator.equipment.weapons.everlasting_moonglow.mechanics:restore_energy'},
    {'id': 'weapon:everlastingmoonglow.expiry', 'name': '窗口结束', 'phase': 'expiry',
     'condition': '十二秒窗口或零点一秒间隔结束', 'effect': '关闭窗口或恢复可回能',
     'implementation': 'gi_simulator.equipment.weapons.everlasting_moonglow.mechanics:expire_moonglow'},
)
