"""匣里龙吟：身份、参数语义与机制索引。"""
SOURCE = 'weapon:lionsroar'
KEY = 'lionsroar'
IDENTITY = 11405

# 上游 r1～r5 values：r1 为 20%（对火/雷附着敌人造成的伤害提升，百分点）。
PARAMETER_SEMANTICS = ('damage_bonus',)


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': 'weapon:lionsroar.damage_bonus',
        'name': '踏火息雷',
        'phase': 'hit',
        'snapshot': 'live',
        'condition': '本次命中时敌人处于火元素或雷元素影响下（含燃烧、感电等并存附着），不限伤害类型与前后台',
        'effect': '造成的伤害提高 20%/24%/28%/32%/36%',
        'implementation': 'gi_simulator.equipment.weapons.lions_roar.mechanics:hit_damage_bonus',
    },
)
