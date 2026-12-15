"""凝雪沉心：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:wintersheavyheart'
KEY = 'wintersheavyheart'
IDENTITY = 14437
PASSIVE_NAME = '寒霜的遗秘'
BUFF_NAME = '银染的血契'

MAX_COUNTED_MEMBERS = 4

# 上游 r1～r5 values 的顺序：冰角色精通 / 雷角色攻击力% / 辉映精通 / 辉映星烁反应伤害提升%
PARAMETER_SEMANTICS = (
    'cryo_elemental_mastery',
    'electro_attack_percent',
    'radiance_elemental_mastery',
    'radiance_stellar_damage_bonus',
)


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.normal',
        'name': BUFF_NAME,
        'phase': 'party_buffs',
        'condition': '装备者未处于「辉映·星烁」时，按队伍中冰元素角色数（至多 4）与雷元素角色数（合计至多 4）计算',
        'effect': '每位冰元素角色提升装备者元素精通，每位雷元素角色提升装备者攻击力',
        'implementation': 'gi_simulator.equipment.weapons.winters_heavy_heart.mechanics:collect_buffs',
    },
    {
        'id': f'{SOURCE}.radiance',
        'name': f'{BUFF_NAME}·辉映·星烁',
        'phase': 'party_buffs',
        'condition': '装备者处于「辉映·星烁」时，按队伍中冰元素与雷元素角色总数（至多 4）计算',
        'effect': '改为每位提升装备者元素精通，且提升装备者造成的星烁反应伤害（无攻击力加成）',
        'snapshot': 'live',
        'implementation': 'gi_simulator.equipment.weapons.winters_heavy_heart.mechanics:collect_buffs',
    },
)
