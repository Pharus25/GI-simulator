"""霜雪誓约：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:covenantoffrostandsnow'
KEY = 'covenantoffrostandsnow'
IDENTITY = 15436
PASSIVE_NAME = '法度的制衡'

# 上游 r1～r5 values：元素精通提升 120～240 点。
PARAMETER_SEMANTICS = ('elemental_mastery',)
BUFF_DURATION = 12
BUFF_FRAMES = BUFF_DURATION * 60
EM_KEY = 'covenantoffrostandsnow.em'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': BUFF_DURATION,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.skill_em',
        'name': PASSIVE_NAME,
        'phase': 'on_cast / collect',
        'condition': '装备者在场施放元素战技时',
        'effect': '12 秒内元素精通提升 120/150/180/210/240 点，再次施放刷新持续时间',
        'implementation': 'gi_simulator.equipment.weapons.covenant_of_frost_and_snow.mechanics:on_skill_cast',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': f'{PASSIVE_NAME}结束',
        'phase': 'expiry',
        'condition': '12 秒持续时间结束',
        'effect': '移除元素精通加成',
        'implementation': 'gi_simulator.equipment.weapons.covenant_of_frost_and_snow.mechanics:expire_in_place',
    },
)
