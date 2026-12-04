"""悠古的磐岩：身份、件数规则与机制索引。"""
SOURCE = 'artifact:archaicpetra'
KEY = 'archaicpetra'
IDENTITY = 15014

EFFECT_2PC = "获得15%岩元素伤害加成。"
EFFECT_4PC = "获得结晶反应形成的晶片或触发月结晶反应时，队伍中所有角色获得35%对应元素伤害加成，持续10秒。同时只能通过该效果获得一种元素伤害加成。"

GEO_BONUS = 15
PARTY_ELEMENTAL_BONUS = 35
DURATION = 10
EXCLUSIVE_GROUP = 'archaicpetra'

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'elemental_damage_bonus': {'geo': GEO_BONUS}}, 'damage_types': []},
    ),
    'manual': (
        {
            'pieces': 4,
            'stats': {},
            'damage_types': [],
            'condition': '装备者在场时获得结晶反应形成的晶片或触发月结晶反应，全队获得35%对应元素（月结晶为水元素）伤害加成，持续10秒；新触发覆盖旧元素并重新计时。',
        },
    ),
}

_IMPL = 'gi_simulator.equipment.artifacts.archaicpetra'
MECHANISMS = (
    {
        'id': f'{SOURCE}.static_2pc',
        'name': '2件套常驻属性',
        'phase': 'collect',
        'condition': '至少装备2件',
        'effect': '岩元素伤害加成提升15%',
        'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs',
    },
    {
        'id': f'{SOURCE}.party_elemental_bonus',
        'name': '4件套全队元素伤害加成',
        'phase': 'event',
        'condition': '至少装备4件且装备者当前在场，收到结晶护盾事件或月结晶反应事件',
        'effect': '全队获得对应元素（月结晶固定为水元素）伤害加成35%，持续10秒；同时只能存在一种，新触发覆盖旧元素并重新计时',
        'implementation': f'{_IMPL}.mechanics:grant_party_elemental_bonus',
    },
)
