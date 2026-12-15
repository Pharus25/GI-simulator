"""黎明神剑：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:harbingerofdawn'
KEY = 'harbingerofdawn'
IDENTITY = 11302
PASSIVE_NAME = '激励'

# 上游 r1～r5 values：暴击率提升 14%～28%（百分点）。
PARAMETER_SEMANTICS = ('crit_rate',)
# 本地描述为「生命值高于90%时」，按严格大于 0.9 实现；gcsim 为 CurrentHPRatio() >= 0.9。
HP_RATIO_THRESHOLD = 0.9


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'hp_ratio_threshold': HP_RATIO_THRESHOLD,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.crit_rate',
        'name': PASSIVE_NAME,
        'phase': 'collect',
        'condition': '装备者当前生命值比例高于 90%（前后台均生效；未初始化生命值时默认满血）',
        'effect': '暴击率提升 14%/17.5%/21%/24.5%/28%',
        'implementation': 'gi_simulator.equipment.weapons.harbinger_of_dawn.mechanics:collect_passive_buffs',
    },
)
