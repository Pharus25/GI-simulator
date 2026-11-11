"""Equipment identity, parameter semantics, and reviewable rule catalog."""
SOURCE = 'artifact:finaleofthedeepgalleries'
KEY = 'finaleofthedeepgalleries'
IDENTITY = 15040


ZERO_ENERGY_BONUS = 60
LOCKOUT_DURATION = 6

PARAMETER_SEMANTICS = ()

ARTIFACT_RULES = {
    'automatic': (
        {
            'pieces': 2,
            'stats': {'elemental_damage_bonus': {'cryo': 15}},
            'damage_types': [],
        },
    ),
    'manual': (
        {
            'pieces': 4,
            'stats': {'damage_bonus': 60},
            'damage_types': ['normal', 'burst'],
            'condition': '通过 EquipmentState 指定当前能量及两类增伤的六秒禁用状态。',
        },
    ),
}

MECHANISMS = (
    {
        'id': 'artifact:finaleofthedeepgalleries.static_2pc',
        'name': '2件套常驻属性',
        'phase': 'collect',
        'condition': '至少装备2件',
        'effect': '冰元素伤害加成15%',
        'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs',
    },
    {
        'id': 'artifact:finaleofthedeepgalleries.zero_energy',
        'name': '零能量增益',
        'phase': 'collect',
        'condition': '普通攻击或元素爆发伤害、当前能量为零且对应增伤未被禁用',
        'effect': '对应伤害类型获得60%伤害加成',
        'implementation': 'gi_simulator.equipment.artifacts.finale_of_deep_galleries.mechanics:collect_passive_buffs',
    },
    {
        'id': 'artifact:finaleofthedeepgalleries.opposite_lockout',
        'name': '异类增伤禁用',
        'phase': 'damage',
        'condition': '普通攻击或元素爆发造成正伤害',
        'effect': '禁用另一类伤害的零能量增伤6秒',
        'implementation': 'gi_simulator.equipment.artifacts.finale_of_deep_galleries.mechanics:block_opposite_damage_bonus',
    },
)
