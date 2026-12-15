"""匣里灭辰：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:dragonsbane'
KEY = 'dragonsbane'
IDENTITY = 13401

PASSIVE_NAME = '踏火止水'
# 上游 r1～r5 values：r1 为 20%（对水/火附着敌人造成的伤害提升，百分点）。
PARAMETER_SEMANTICS = ('damage_bonus',)
AFFECTED_AURAS = ('hydro', 'pyro', 'burning')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.damage_bonus',
        'name': PASSIVE_NAME,
        'phase': 'hit',
        'snapshot': 'live',
        'condition': '本次命中反应前敌人处于水元素或火元素影响下（含燃烧、感电及冻结后剩余水元素；按 HitContext.enemy_auras 判断）',
        'effect': '造成的伤害提高 20%/24%/28%/32%/36%',
        'implementation': 'gi_simulator.equipment.weapons.dragonsbane.mechanics:hit_damage_bonus',
    },
)
