"""织月者的曙色：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:moonweaversdawn'
KEY = 'moonweaversdawn'
IDENTITY = 11434

PARAMETER_SEMANTICS = ('burst_damage_bonus', 'burst_bonus_60', 'burst_bonus_40')
PASSIVE_NAME = '秘银的血告'
ENERGY_TIER_HIGH = 60
ENERGY_TIER_LOW = 40


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.burst_damage',
        'name': PASSIVE_NAME,
        'phase': 'buffs',
        'snapshot': 'live',
        'condition': f'装备者造成元素爆发伤害（含后台）；元素能量上限 ≤{ENERGY_TIER_HIGH} / ≤{ENERGY_TIER_LOW} 时额外提升（取较高档，不叠加；无能量角色按 0 计）',
        'effect': '元素爆发造成的伤害提高，并按能量上限档位获得额外伤害提升',
        'implementation': 'gi_simulator.equipment.weapons.moonweavers_dawn.mechanics:collect_passive_buffs',
    },
)
