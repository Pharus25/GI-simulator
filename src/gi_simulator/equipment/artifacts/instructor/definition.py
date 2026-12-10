"""教官：身份、件数规则与机制索引。"""
SOURCE = 'artifact:instructor'
KEY = 'instructor'
IDENTITY = 10007

EFFECT_2PC = "元素精通提高80点。"
EFFECT_4PC = "触发元素反应后，队伍中所有角色的元素精通提高120点，持续8秒。"

MASTERY = 80
PARTY_MASTERY = 120
DURATION = 8
EXCLUSIVE_GROUP = 'instructor'

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'elemental_mastery': MASTERY}, 'damage_types': []},
    ),
    'manual': (
        {
            'pieces': 4,
            'stats': {'elemental_mastery': PARTY_MASTERY},
            'damage_types': [],
            'condition': '装备者在场触发元素反应后，队伍中所有角色的元素精通提高120点，持续8秒；重复触发刷新持续时间，多名装备者不叠加。',
        },
    ),
}

_IMPL = 'gi_simulator.equipment.artifacts.instructor'
MECHANISMS = (
    {
        'id': f'{SOURCE}.static_2pc',
        'name': '2件套常驻属性',
        'phase': 'collect',
        'condition': '至少装备2件',
        'effect': '元素精通提高80点',
        'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs',
    },
    {
        'id': f'{SOURCE}.party_mastery',
        'name': '4件套全队元素精通',
        'phase': 'event',
        'condition': '至少装备4件且装备者当前在场，装备者触发元素反应（燃烧进行中的再次附着除外）',
        'effect': '队伍中所有角色的元素精通提高120点，持续8秒；重复触发刷新持续时间，多名装备者不叠加',
        'implementation': f'{_IMPL}.mechanics:grant_party_mastery',
    },
)
