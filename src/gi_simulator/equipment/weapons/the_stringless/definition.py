"""绝弦：身份、参数语义与机制索引。"""
SOURCE = 'weapon:thestringless'
KEY = 'thestringless'
IDENTITY = 15402

# 上游 r1～r5 values（百分点）：r1 为 24%。
PARAMETER_SEMANTICS = ('skill_burst_bonus',)


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:thestringless.bonus', 'name': '无矢之歌', 'phase': 'collect', 'condition': '装备',
     'effect': '元素战技与元素爆发的伤害按精炼提高',
     'implementation': 'gi_simulator.equipment.weapons.the_stringless.mechanics:collect_passive_buffs'},
)
