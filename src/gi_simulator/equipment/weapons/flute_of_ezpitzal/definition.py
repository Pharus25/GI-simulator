"""息燧之笛 / 虹的行迹：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:fluteofezpitzal'
KEY = 'fluteofezpitzal'
IDENTITY = 11431

FOOTPRINT_KEY = 'footprintoftherainbow'
FOOTPRINT_IDENTITY = 13431

PARAMETER_SEMANTICS = ('defense_percent',)
PASSIVE_NAME = '镜与烟色的隐谜'
FOOTPRINT_PASSIVE_NAME = '流水与泉的约定'
PASSIVE_NAMES = {
    KEY: PASSIVE_NAME,
    FOOTPRINT_KEY: FOOTPRINT_PASSIVE_NAME,
}
BUFF_DURATION = 15


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


def mechanisms_for(key, name=PASSIVE_NAME):
    """同效果武器的各自机制索引。"""
    return (
        {
            'id': f'weapon:{key}.skill_def',
            'name': name,
            'phase': 'on_cast',
            'condition': '装备者在场施放元素战技（后续动作不触发）',
            'effect': '防御力提升 15 秒，再次施放刷新持续时间',
            'implementation': 'gi_simulator.equipment.weapons.flute_of_ezpitzal.mechanics:on_skill_cast',
        },
    )


MECHANISMS = mechanisms_for(KEY, PASSIVE_NAME)
FOOTPRINT_MECHANISMS = mechanisms_for(FOOTPRINT_KEY, FOOTPRINT_PASSIVE_NAME)
