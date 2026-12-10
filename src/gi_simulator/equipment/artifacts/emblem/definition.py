"""绝缘之旗印：身份、件数规则与机制索引。"""
SOURCE = 'artifact:emblemofseveredfate'
KEY = 'emblemofseveredfate'
IDENTITY = 15020

EFFECT_2PC = "元素充能效率提高20%。"
EFFECT_4PC = "基于元素充能效率的25%，提高元素爆发造成的伤害。至多通过这种方式获得75%提升。"

ENERGY_RECHARGE = 20
ER_TO_BURST = 25  # 元素充能效率的 25%
MAX_BURST_BONUS = 75

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'energy_recharge': ENERGY_RECHARGE}, 'damage_types': []},
    ),
    'manual': (
        {
            'pieces': 4,
            'stats': {'damage_bonus': MAX_BURST_BONUS},
            'damage_types': ['burst'],
            'condition': '元素爆发命中时按装备者当前元素充能效率（含 100% 基础）的 25% 提高伤害，至多 75%。',
        },
    ),
}

MECHANISMS = (
    {
        'id': 'artifact:emblemofseveredfate.static_2pc',
        'name': '2件套常驻属性',
        'phase': 'collect',
        'condition': '至少装备2件',
        'effect': '元素充能效率提高20%',
        'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs',
    },
    {
        'id': 'artifact:emblemofseveredfate.burst_bonus',
        'name': '4件套爆发增伤',
        'phase': 'hit',
        'condition': '至少装备4件，装备者的元素爆发伤害',
        'effect': '按当前元素充能效率的25%提高伤害，至多75%',
        'implementation': 'gi_simulator.equipment.artifacts.emblem.mechanics:burst_bonus',
    },
)
