"""风花之颂：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:windblumeode'
KEY = 'windblumeode'
IDENTITY = 15413

PASSIVE_NAME = '风花之愿'
# 上游 r1～r5 values：r1 为 16%（施放元素战技后攻击力提升，百分点）。
PARAMETER_SEMANTICS = ('attack_percent',)
BUFF_DURATION = 6
BUFF_KEY = 'windblumeode.atk'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': BUFF_DURATION,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.skill_atk',
        'name': PASSIVE_NAME,
        'phase': 'on_cast / collect',
        'condition': '装备者在前台施放元素战技',
        'effect': '6 秒内攻击力提升 16%/20%/24%/28%/32%，再次施放刷新持续时间',
        'implementation': 'gi_simulator.equipment.weapons.windblume_ode.mechanics:on_skill_cast',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '6 秒持续时间结束',
        'effect': '移除攻击力提升',
        'implementation': 'gi_simulator.equipment.weapons.windblume_ode.mechanics:expire_in_place',
    },
)
