"""赌徒：身份、件数规则与机制索引。"""
SOURCE = 'artifact:gambler'
KEY = 'gambler'
IDENTITY = 10008

EFFECT_2PC = "元素战技造成的伤害提升20%。"
EFFECT_4PC = "击败敌人时，有100%概率清除元素战技的冷却时间。该效果每15秒至多触发一次。"

SKILL_BONUS = 20

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'damage_bonus': SKILL_BONUS}, 'damage_types': ['skill']},
    ),
    'manual': (
        {'pieces': 4, 'stats': {}, 'damage_types': [],
         'condition': '击败敌人时清除元素战技冷却（15 秒一次）；引擎不模拟敌人死亡，不触发（gcsim 默认同样不触发）。'},
    ),
}

MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '元素战技造成的伤害提升20%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
)
