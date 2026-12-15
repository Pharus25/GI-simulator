"""证誓之明瞳：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:oathsworneye'
KEY = 'oathsworneye'
IDENTITY = 14415

PASSIVE_NAME = '微光的海渊民'
# 上游 r1～r5 values：r1 为 24%（元素充能效率提升，百分点）。
PARAMETER_SEMANTICS = ('energy_recharge',)
BUFF_SECONDS = 10
BUFF_FRAMES = BUFF_SECONDS * 60
BUFF_KEY = 'oathsworneye.er'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': BUFF_SECONDS,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.er',
        'name': PASSIVE_NAME,
        'phase': 'on_cast / collect',
        'condition': '装备者在前台施放元素战技时（动作开始时）',
        'effect': '10 秒内元素充能效率提升 24%/30%/36%/42%/48%，再次触发刷新持续时间',
        'implementation': 'gi_simulator.equipment.weapons.oathsworn_eye.mechanics:on_skill_cast',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '增益到期',
        'phase': 'expiry',
        'condition': '10 秒（600 帧）持续时间结束（到期帧仍生效，下一帧失效）',
        'effect': '清除元素充能效率加成',
        'implementation': 'gi_simulator.equipment.weapons.oathsworn_eye.mechanics:expire_in_place',
    },
)
