"""四风原典：身份、参数语义与机制索引。"""
SOURCE = 'weapon:lostprayertothesacredwinds'
KEY = 'lostprayertothesacredwinds'
IDENTITY = 14502
PASSIVE_NAME = '无边际的眷顾'
MAX_STACKS = 4
STACK_INTERVAL_SECONDS = 4

# 上游 r1～r5 values（百分点）：每层全元素伤害加成（r1 为 8%）。
PARAMETER_SEMANTICS = ('elemental_damage_per_stack',)


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_MECHANICS = 'gi_simulator.equipment.weapons.lost_prayer_to_the_sacred_winds.mechanics'
_BATTLE = 'gi_simulator.equipment.weapons.lost_prayer_to_the_sacred_winds.battle'
MECHANISMS = (
    {
        'id': f'{SOURCE}.stacks',
        'name': f'{PASSIVE_NAME}·元素伤害加成',
        'phase': 'buffs',
        'condition': '装备者在场每 4 秒叠加 1 层，至多 4 层（移动速度提高 10% 不参与伤害计算）',
        'effect': '每层使装备者获得按精炼提升的全元素伤害加成',
        'implementation': f'{_MECHANICS}:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.switch',
        'name': f'{PASSIVE_NAME}·离场清空',
        'phase': 'switch',
        'condition': '装备者退场',
        'effect': '清除已叠加的元素伤害加成层数',
        'implementation': f'{_MECHANICS}:clear_on_leave',
    },
    {
        'id': f'{SOURCE}.battle',
        'name': f'{PASSIVE_NAME}·定时叠层',
        'phase': 'battle',
        'condition': '战斗开始起每 4 秒检查一次，若装备者处于场上且未满 4 层',
        'effect': '叠加 1 层元素伤害加成',
        'implementation': f'{_BATTLE}:initialize',
    },
)
