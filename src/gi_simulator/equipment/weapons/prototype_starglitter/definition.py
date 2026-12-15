"""试作星镰：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:prototypestarglitter'
KEY = 'prototypestarglitter'
IDENTITY = 13402

PASSIVE_NAME = '嗜魔'
# 上游 r1～r5 values：r1 为 8%（普攻与重击伤害提高，百分点）。
# 注意：gcsim 源码 (spear/prototype/prototype.go) 将此加成错写为 attributes.ATKP，
# 本项目按本地游戏文本实现为普通攻击与重击的伤害加成 (damage_bonus)。
PARAMETER_SEMANTICS = ('normal_charged_damage_bonus',)

MAX_STACKS = 2
DURATION_SECONDS = 12
DURATION_FRAMES = DURATION_SECONDS * 60
WINDOW_KEY = 'prototype_starglitter.buff'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.damage_bonus',
        'name': PASSIVE_NAME,
        'phase': 'cast',
        'snapshot': 'live',
        'condition': '装备者本人在场施放元素战技后',
        'effect': '普通攻击和重击造成的伤害提高 8%/10%/12%/14%/16%，持续 12 秒，至多叠加 2 层；再次施放叠加并刷新全部层数的持续时间',
        'implementation': 'gi_simulator.equipment.weapons.prototype_starglitter.mechanics:on_skill_cast',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '状态到期',
        'phase': 'expiry',
        'condition': '12 秒持续时间结束',
        'effect': '全部层数清零',
        'implementation': 'gi_simulator.equipment.weapons.prototype_starglitter.mechanics:expire_prototype_starglitter',
    },
)
