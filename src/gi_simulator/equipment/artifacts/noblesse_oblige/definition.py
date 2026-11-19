"""昔日宗室之仪：身份、件数规则与机制索引。"""
SOURCE = 'artifact:noblesseoblige'
KEY = 'noblesseoblige'
IDENTITY = 15007

EFFECT_2PC = "元素爆发造成的伤害提升20%。"
EFFECT_4PC = "施放元素爆发后，队伍中所有角色攻击力提升20%，持续12秒。该效果不可叠加。"

BURST_BONUS = 20
PARTY_ATTACK = 20
PARTY_DURATION = 12
EXCLUSIVE_GROUP = 'noblesseoblige'

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'damage_bonus': BURST_BONUS}, 'damage_types': ['burst']},
    ),
    'manual': (
        {
            'pieces': 4,
            'stats': {'attack_percent': PARTY_ATTACK},
            'damage_types': [],
            'condition': '装备者施放元素爆发时为全队施加十二秒攻击力提升；多名装备者的效果不叠加，只刷新持续时间。',
        },
    ),
}

MECHANISMS = (
    {
        'id': 'artifact:noblesseoblige.static_2pc',
        'name': '2件套常驻属性',
        'phase': 'collect',
        'condition': '至少装备2件',
        'effect': '元素爆发伤害提升20%',
        'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs',
    },
    {
        'id': 'artifact:noblesseoblige.party_attack',
        'name': '4件套全队攻击力',
        'phase': 'cast',
        'condition': '至少装备4件，装备者施放元素爆发（追击动作除外）',
        'effect': '全队攻击力提升20%，持续12秒，不可叠加',
        'implementation': 'gi_simulator.equipment.artifacts.noblesse_oblige.mechanics:grant_party_attack',
    },
)
