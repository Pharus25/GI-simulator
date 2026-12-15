"""罗网勾针：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:snarehook'
KEY = 'snarehook'
IDENTITY = 15433
PASSIVE_NAME = '矫捷无影'

# 上游 r1～r5 values：基础元素精通提升 60～120 点；月兆·满辉额外提升 60～120 点。
PARAMETER_SEMANTICS = ('elemental_mastery', 'ascendant_elemental_mastery')
BUFF_DURATION = 12
BUFF_FRAMES = BUFF_DURATION * 60
EM_KEY = 'snarehook.em'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': BUFF_DURATION,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.reaction_em',
        'name': PASSIVE_NAME,
        'phase': 'on_event / collect',
        'condition': '装备者触发元素反应（含后台、月反应与星烁反应，不含持续燃烧跳伤及超绽放、烈绽放）',
        'effect': '12 秒内元素精通提升 60/75/90/105/120 点（月兆·满辉时额外提升 60/75/90/105/120 点），再次触发刷新持续时间',
        'implementation': 'gi_simulator.equipment.weapons.snare_hook.mechanics:on_reaction',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': f'{PASSIVE_NAME}结束',
        'phase': 'expiry',
        'condition': '12 秒持续时间结束',
        'effect': '移除元素精通加成',
        'implementation': 'gi_simulator.equipment.weapons.snare_hook.mechanics:expire_in_place',
    },
)
