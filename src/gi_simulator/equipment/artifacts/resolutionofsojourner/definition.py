"""行者之心：身份、件数规则与机制索引。"""
SOURCE = 'artifact:resolutionofsojourner'
KEY = 'resolutionofsojourner'
IDENTITY = 10001

EFFECT_2PC = "攻击力提高18%。"
EFFECT_4PC = "重击的暴击率提升30%。"

ATTACK_BONUS = 18
CHARGED_CRIT_RATE = 30

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'attack_percent': ATTACK_BONUS}, 'damage_types': []},
        {'pieces': 4, 'stats': {'crit_rate': CHARGED_CRIT_RATE}, 'damage_types': ['charged']},
    ),
    'manual': (),
}

MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '攻击力提高18%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': f'{SOURCE}.static_4pc', 'name': '4件套常驻属性', 'phase': 'collect', 'condition': '至少装备4件',
     'effect': '重击的暴击率提升30%（只作用于重击，gcsim 同）', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
)
