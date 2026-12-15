"""寸心余响：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:echoesoftheheart'
KEY = 'echoesoftheheart'
IDENTITY = 14436
PASSIVE_NAME = '誓言的回音'

BUFF_SECONDS = 12
BUFF_FRAMES = BUFF_SECONDS * 60
EM_KEY = 'echoesoftheheart.em'
STELLAR_KEY = 'echoesoftheheart.stellar'

# 上游 r1～r5 values 的顺序：元素精通提升 / 星烁反应伤害提升%
PARAMETER_SEMANTICS = ('elemental_mastery', 'stellar_damage_bonus')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.reaction_em',
        'name': f'{PASSIVE_NAME}·元素精通',
        'phase': 'event / collect_buffs',
        'condition': '装备者触发任意元素反应（后台可触发）',
        'effect': '元素精通提升，持续 12 秒，再次触发刷新持续时间',
        'implementation': 'gi_simulator.equipment.weapons.echoes_of_the_heart.mechanics:on_reaction',
    },
    {
        'id': f'{SOURCE}.stellar',
        'name': f'{PASSIVE_NAME}·星烁反应伤害',
        'phase': 'event / collect_buffs',
        'condition': '装备者触发星超导或星扩散（后台可触发）',
        'effect': '装备者造成的星烁反应伤害提升（含直接星烁伤害），持续 12 秒，再次触发刷新持续时间',
        'snapshot': 'live',
        'implementation': 'gi_simulator.equipment.weapons.echoes_of_the_heart.mechanics:on_reaction',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '12 秒持续时间结束',
        'effect': '移除元素精通或星烁反应伤害提升效果',
        'implementation': 'gi_simulator.equipment.weapons.echoes_of_the_heart.mechanics:expire_echoes_of_the_heart',
    },
)
