"""万国诸海图谱：身份、参数语义与机制索引。"""
SOURCE = 'weapon:mappamare'
KEY = 'mappamare'
IDENTITY = 14407
PASSIVE_NAME = '注能之卷'

# 上游 r1～r5 values（百分点）：r1 为每层 8%。
PARAMETER_SEMANTICS = ('elemental_damage_per_stack',)

MAX_STACKS = 2
BUFF_SECONDS = 10
BUFF_FRAMES = BUFF_SECONDS * 60
BUFF_KEY = 'mappamare.buff'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.stacks',
        'name': PASSIVE_NAME,
        'phase': 'collect / event',
        'condition': '装备者在场时触发任意元素反应（含超绽放、烈绽放等，不含燃烧持续伤害）',
        'effect': '获得 1 层全元素伤害加成（火水冰雷风岩草，不含物理），至多 2 层，持续 10 秒并刷新持续时间',
        'implementation': 'gi_simulator.equipment.weapons.mappa_mare.mechanics:on_reaction',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '增益到期',
        'phase': 'expiry',
        'condition': '10 秒（600 帧）持续时间结束（到期帧仍生效，下一帧失效）',
        'effect': '清除全元素伤害加成与层数',
        'implementation': 'gi_simulator.equipment.weapons.mappa_mare.mechanics:expire_mappa_mare',
    },
)
