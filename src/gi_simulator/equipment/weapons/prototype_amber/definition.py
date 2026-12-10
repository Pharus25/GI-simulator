"""试作金珀：身份、参数语义与机制索引。"""
SOURCE = 'weapon:prototypeamber'
KEY = 'prototypeamber'
IDENTITY = 14406

# 上游 r1～r5 values：r1 为 4（每次元素能量）/ 4%（每次治疗的生命值上限百分比）。
PARAMETER_SEMANTICS = ('energy', 'healing_percent')

DURATION = 6
INTERVAL = 2
TICKS = DURATION // INTERVAL        # gcsim：施放后第 2、4、6 秒各一次


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:prototypeamber.tick', 'name': '施放爆发后回能与治疗', 'phase': 'battle / explicit',
     'condition': '装备者在场施放元素爆发后六秒内每两秒（按帧战斗自动安排；显式接口用 tick_effects 结算每一次）',
     'effect': '装备者恢复元素能量；队伍中所有角色恢复各自生命值上限一定比例的生命值（装备者治疗加成生效）',
     'implementation': 'gi_simulator.equipment.weapons.prototype_amber.mechanics:tick_effects'},
)
