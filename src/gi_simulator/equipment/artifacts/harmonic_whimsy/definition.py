"""谐律异想断章：身份、件数规则与机制索引。"""
SOURCE = 'artifact:fragmentofharmonicwhimsy'
KEY = 'fragmentofharmonicwhimsy'
IDENTITY = 15035

EFFECT_2PC = "攻击力提高18%。"
EFFECT_4PC = "生命之契的数值提升或降低时，角色造成的伤害提升18%，该效果持续6秒，至多叠加3次。"
ATTACK_BONUS = 18
DAMAGE_BONUS = 18
DURATION = 6
MAX_STACKS = 3

ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'attack_percent': ATTACK_BONUS}, 'damage_types': []},),
    'manual': ({'pieces': 4, 'stats': {'damage_bonus': DAMAGE_BONUS * MAX_STACKS}, 'damage_types': [],
                'condition': '装备者的生命之契数值变化时叠加一层伤害提升（至多 3 层，共用 6 秒并刷新，gcsim 同）。'},),
}

MECHANISMS = (
    {'id': 'artifact:fragmentofharmonicwhimsy.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect',
     'condition': '至少装备2件', 'effect': '攻击力提高18%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': 'artifact:fragmentofharmonicwhimsy.stacks', 'name': '生命之契变化叠层', 'phase': 'on_health_events',
     'condition': '至少装备4件，装备者的生命之契数值提升或降低', 'effect': '每层伤害 +18%，至多 3 层，共用 6 秒持续时间',
     'implementation': 'gi_simulator.equipment.artifacts.harmonic_whimsy.mechanics:on_health_events'},
)
