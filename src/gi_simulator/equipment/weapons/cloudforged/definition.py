"""筑云：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:cloudforged'
KEY = 'cloudforged'
IDENTITY = 15426

PASSIVE_NAME = '镌岩为坊'
# 上游 r1～r5 values：r1 为 40（每层元素精通）。
PARAMETER_SEMANTICS = ('elemental_mastery_per_stack',)
MAX_STACKS = 2
BUFF_DURATION = 18
STACKS_KEY = 'cloudforged.stacks'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'max_stacks': MAX_STACKS,
        'duration': BUFF_DURATION,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.stacks',
        'name': PASSIVE_NAME,
        'phase': 'energy / collect',
        'condition': '装备者的元素能量实际减少（施放元素爆发消耗能量、能量被扣除；能量为 0 时被扣除不算）；'
                     '前台后台均可；层数已过期时先清零',
        'effect': '叠 1 层（至多 2 层），每层元素精通提升 40/50/60/70/80 点，持续 18 秒，每次触发刷新持续时间',
        'implementation': 'gi_simulator.equipment.weapons.cloudforged.mechanics:gain_stack_in_place',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '18 秒内没有再次触发',
        'effect': '层数清零',
        'implementation': 'gi_simulator.equipment.weapons.cloudforged.mechanics:expire_in_place',
    },
)
