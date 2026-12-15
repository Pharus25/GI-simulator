"""鹮穿之喙：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:ibispiercer'
KEY = 'ibispiercer'
IDENTITY = 15419

PASSIVE_NAME = '秘智之眸的青睐'
# 上游 r1～r5 values：r1 为 "40"（每层元素精通）。
PARAMETER_SEMANTICS = ('elemental_mastery_per_stack',)

MAX_STACKS = 2
BUFF_SECONDS = 6
BUFF_FRAMES = BUFF_SECONDS * 60
ICD_SECONDS = 0.5
ICD_FRAMES = round(ICD_SECONDS * 60)

STACKS_KEY = 'ibispiercer.stacks'
ICD_KEY = 'ibispiercer.icd'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'max_stacks': MAX_STACKS,
        'duration': BUFF_SECONDS,
        'cooldown': ICD_SECONDS,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.stacks',
        'name': PASSIVE_NAME,
        'phase': 'on_hit / collect',
        'condition': '装备者在前台以重击（不含反应伤害）命中敌人，且不在 0.5 秒（30 帧）触发间隔中',
        'effect': '获得 1 层增益（至多 2 层），每层提升元素精通 40/50/60/70/80 点，刷新持续时间 6 秒（360 帧）',
        'implementation': 'gi_simulator.equipment.weapons.ibis_piercer.mechanics:on_charged_hit',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '6 秒内未再次触发叠层',
        'effect': '清空层数',
        'implementation': 'gi_simulator.equipment.weapons.ibis_piercer.mechanics:expire_in_place',
    },
)
