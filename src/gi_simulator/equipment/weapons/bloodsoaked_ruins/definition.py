"""血染荒城：身份、参数语义与机制索引。"""
SOURCE = 'weapon:bloodsoakedruins'
KEY = 'bloodsoakedruins'
IDENTITY = 13516

# 上游 r1～r5 values 的顺序：r1 为 36%（月感电伤害，百分点）/ 28%（暴击伤害，百分点）/ 12（元素能量）。
PARAMETER_SEMANTICS = ('lunar_charged_bonus', 'crit_damage', 'energy')

REQUIEM_NAME = '荒落的挽歌'
BURST_WINDOW = 3.5
REQUIEM_DURATION = 6
ENERGY_INTERVAL = 14


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:bloodsoakedruins.burst', 'name': '爆发后月感电增伤', 'phase': 'on_cast / prepare_reaction_damage',
     'condition': '装备者施放元素爆发后 3.5 秒内', 'effect': '装备者参与的月感电反应伤害按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.bloodsoaked_ruins.mechanics:lunar_modifiers'},
    {'id': 'weapon:bloodsoakedruins.requiem', 'name': REQUIEM_NAME, 'phase': 'event / collect',
     'condition': '装备者触发月感电反应', 'effect': '暴击伤害按精炼提升，持续 6 秒',
     'implementation': 'gi_simulator.equipment.weapons.bloodsoaked_ruins.mechanics:on_lunar_charged'},
    {'id': 'weapon:bloodsoakedruins.energy', 'name': f'{REQUIEM_NAME}·元素能量', 'phase': 'event',
     'condition': '同上，且 14 秒限频就绪', 'effect': '为装备者恢复元素能量',
     'implementation': 'gi_simulator.equipment.weapons.bloodsoaked_ruins.mechanics:on_lunar_charged'},
    {'id': 'weapon:bloodsoakedruins.expiry', 'name': '效果结束与限频恢复', 'phase': 'expiry',
     'condition': '爆发窗口、荒落的挽歌或限频时间结束', 'effect': '移除效果或恢复可触发状态',
     'implementation': 'gi_simulator.equipment.weapons.bloodsoaked_ruins.mechanics:expire_bloodsoaked'},
)
