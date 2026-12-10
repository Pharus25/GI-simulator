"""「渔获」：身份、参数语义与机制索引。"""
SOURCE = 'weapon:thecatch'
KEY = 'thecatch'
IDENTITY = 13415

# 上游 r1～r5 values（百分点）：r1 为 16% / 6%。
PARAMETER_SEMANTICS = ('burst_damage_bonus', 'burst_crit_rate')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:thecatch.burst', 'name': '船歌', 'phase': 'buffs',
     'condition': '装备者的元素爆发伤害', 'effect': '伤害与暴击率按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.the_catch.mechanics:burst_buffs'},
)
