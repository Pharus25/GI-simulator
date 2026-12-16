"""神射手之誓：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:sharpshootersoath'
KEY = 'sharpshootersoath'
IDENTITY = 15302
PASSIVE_NAME = '精准'

# 上游 r1～r5 values（百分点）：24%/30%/36%/42%/48%（针对要害造成的伤害提升）。
PARAMETER_SEMANTICS = ('damage_bonus',)


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.weak_point',
        'name': PASSIVE_NAME,
        'phase': 'hit_buffs',
        'snapshot': 'live',
        'condition': '命中要害（action.params.weakspot == 1 或显式输入 weak_point_hit=True），不限伤害类型与前后台',
        'effect': '针对要害造成的伤害提高 24%/30%/36%/42%/48%',
        'implementation': 'gi_simulator.equipment.weapons.sharpshooters_oath.mechanics:hit_weak_point_bonus',
    },
)
