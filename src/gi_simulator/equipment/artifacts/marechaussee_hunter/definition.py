"""逐影猎人：身份、件数规则与机制索引。"""
SOURCE = 'artifact:marechausseehunter'
KEY = 'marechausseehunter'
IDENTITY = 15031

EFFECT_2PC = "普通攻击与重击造成的伤害提高15%。"
EFFECT_4PC = "当前生命值提升或降低时，暴击率提升12%，该效果持续5秒，至多叠加3次。"
ATTACK_BONUS = 15
CRIT_RATE = 12
DURATION = 5
MAX_STACKS = 3

ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'damage_bonus': ATTACK_BONUS}, 'damage_types': ['normal', 'charged']},),
    'manual': ({'pieces': 4, 'stats': {'crit_rate': CRIT_RATE * MAX_STACKS}, 'damage_types': [],
                'condition': '当前生命值变化时叠加一层暴击率（至多 3 层，共用 5 秒并刷新，gcsim 同）。'},),
}

MECHANISMS = (
    {'id': 'artifact:marechausseehunter.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect',
     'condition': '至少装备2件', 'effect': '普通攻击与重击伤害提高15%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': 'artifact:marechausseehunter.stacks', 'name': '生命变化叠层', 'phase': 'on_health_events',
     'condition': '至少装备4件，装备者当前生命值提升或降低', 'effect': '每层暴击率 +12%，至多 3 层，共用 5 秒持续时间',
     'implementation': 'gi_simulator.equipment.artifacts.marechaussee_hunter.mechanics:on_health_events'},
)
