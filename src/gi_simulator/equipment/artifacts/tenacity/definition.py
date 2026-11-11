"""Equipment identity, parameter semantics, and reviewable rule catalog."""
SOURCE = 'artifact:tenacityofthemillelith'
KEY = 'tenacityofthemillelith'
IDENTITY = 15017


ATTACK_BONUS = 20
SHIELD_BONUS = 30
BUFF_DURATION = 3
TRIGGER_INTERVAL = 0.5

PARAMETER_SEMANTICS = ()

ARTIFACT_RULES = {
    'automatic': (
        {
            'pieces': 2,
            'stats': {'hp_percent': 20},
            'damage_types': [],
        },
    ),
    'manual': (
        {
            'pieces': 4,
            'stats': {'attack_percent': 20, 'shield_strength': 30},
            'damage_types': [],
            'condition': '战技命中后触发；调用方确认0.5秒触发资格，3秒到期。',
        },
    ),
}

MECHANISMS = (
    {
        'id': 'artifact:tenacityofthemillelith.static_2pc',
        'name': '2件套常驻属性',
        'phase': 'collect',
        'condition': '至少装备2件',
        'effect': '生命值提升20%',
        'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs',
    },
    {
        'id': 'artifact:tenacityofthemillelith.skill_hit',
        'name': '战技命中增益',
        'phase': 'hit',
        'condition': '元素战技命中且显式0.5秒门控就绪',
        'effect': '全队获得独占20%攻击力及30%护盾强效，持续3秒',
        'implementation': 'gi_simulator.equipment.artifacts.tenacity.mechanics:trigger_skill_hit',
    },
)
