"""支离轮光：身份、参数语义与机制索引。"""
SOURCE = 'weapon:fracturedhalo'
KEY = 'fracturedhalo'
IDENTITY = 13515

# 上游 r1～r5 values 的顺序：r1 为 24%（攻击力，百分点）/ 40%（月感电伤害提升，百分点）。
PARAMETER_SEMANTICS = ('attack_percent', 'lunar_charged_bonus')

EDICT_NAME = '流电圣敕'
WINDOW_DURATION = 20
EDICT_DURATION = 20


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:fracturedhalo.attack', 'name': '攻击力提升', 'phase': 'on_cast / collect',
     'condition': '装备者施放元素战技或元素爆发后 20 秒内', 'effect': '按精炼提高装备者攻击力',
     'implementation': 'gi_simulator.equipment.weapons.fractured_halo.mechanics:open_window'},
    {'id': 'weapon:fracturedhalo.edict', 'name': EDICT_NAME, 'phase': 'event',
     'condition': '攻击力提升期间装备者创造护盾（护盾事件）', 'effect': '获得 20 秒流电圣敕',
     'implementation': 'gi_simulator.equipment.weapons.fractured_halo.mechanics:grant_edict'},
    {'id': 'weapon:fracturedhalo.edict_bonus', 'name': f'{EDICT_NAME}·月感电增伤', 'phase': 'prepare_reaction_damage',
     'condition': '流电圣敕存在，队伍角色造成月感电伤害（含直接月感电）', 'effect': '按精炼提升月感电反应伤害',
     'implementation': 'gi_simulator.equipment.weapons.fractured_halo.mechanics:lunar_modifiers'},
    {'id': 'weapon:fracturedhalo.expiry', 'name': '效果结束', 'phase': 'expiry',
     'condition': '攻击力提升或流电圣敕时间结束', 'effect': '移除对应效果',
     'implementation': 'gi_simulator.equipment.weapons.fractured_halo.mechanics:expire_fractured_halo'},
)
