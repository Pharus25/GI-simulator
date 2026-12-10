"""帷间夜曲：身份、参数语义与机制索引。"""
SOURCE = 'weapon:nocturnescurtaincall'
KEY = 'nocturnescurtaincall'
IDENTITY = 14522

# 上游 r1～r5 values 的顺序：r1 为 10%（生命值上限）/ 14（元素能量）/ 14%（神酒生命值上限）/ 60%（月曜反应暴伤），
# 百分比为百分点。
PARAMETER_SEMANTICS = ('hp_percent', 'energy', 'wine_hp_percent', 'lunar_crit_damage')

WINE_NAME = '丰饶海的神酒'
WINE_DURATION = 12
ENERGY_INTERVAL = 18


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:nocturnescurtaincall.hp', 'name': '生命值上限', 'phase': 'collect',
     'condition': '装备即生效', 'effect': '按精炼提高生命值上限',
     'implementation': 'gi_simulator.equipment.weapons.nocturnes_curtain_call.mechanics:collect_passive_buffs'},
    {'id': 'weapon:nocturnescurtaincall.wine', 'name': WINE_NAME, 'phase': 'event / on_reaction_damage',
     'condition': '装备者触发月曜反应，或对敌人造成月曜反应伤害（后台也可触发）',
     'effect': '获得 12 秒丰饶海的神酒：生命值上限进一步提高，月曜反应伤害的暴击伤害提升',
     'implementation': 'gi_simulator.equipment.weapons.nocturnes_curtain_call.mechanics:gain_wine'},
    {'id': 'weapon:nocturnescurtaincall.energy', 'name': '元素能量', 'phase': 'event / on_reaction_damage',
     'condition': '同上，且 18 秒限频就绪', 'effect': '为装备者恢复元素能量',
     'implementation': 'gi_simulator.equipment.weapons.nocturnes_curtain_call.mechanics:gain_wine'},
    {'id': 'weapon:nocturnescurtaincall.crit', 'name': f'{WINE_NAME}·暴击伤害', 'phase': 'prepare_reaction_damage',
     'condition': '神酒存在，装备者参与的月曜反应伤害', 'effect': '该贡献者的暴击伤害按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.nocturnes_curtain_call.mechanics:lunar_modifiers'},
    {'id': 'weapon:nocturnescurtaincall.expiry', 'name': '效果结束与限频恢复', 'phase': 'expiry',
     'condition': '神酒或限频时间结束', 'effect': '移除效果或恢复可触发状态',
     'implementation': 'gi_simulator.equipment.weapons.nocturnes_curtain_call.mechanics:expire_nocturnes'},
)
