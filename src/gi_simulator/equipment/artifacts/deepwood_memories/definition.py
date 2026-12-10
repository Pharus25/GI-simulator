"""深林的记忆：身份、件数规则与机制索引。"""
SOURCE = 'artifact:deepwoodmemories'
KEY = 'deepwoodmemories'
IDENTITY = 15025

EFFECT_2PC = "获得15%草元素伤害加成。"
EFFECT_4PC = "元素战技或元素爆发命中敌人后，使命中目标的草元素抗性降低30%，持续8秒。装备者处于队伍后台时，依然能触发该效果。"
DENDRO_BONUS = 15
SHRED = 30
SHRED_DURATION = 8

ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'elemental_damage_bonus': {'dendro': DENDRO_BONUS}}, 'damage_types': []},),
    'manual': ({'pieces': 4, 'stats': {}, 'damage_types': [],
                'condition': '元素战技或元素爆发命中后，敌人草元素抗性降低 30%，持续 8 秒（多件不叠加）。'},),
}

MECHANISMS = (
    {'id': 'artifact:deepwoodmemories.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect',
     'condition': '至少装备2件', 'effect': '草元素伤害加成 +15%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': 'artifact:deepwoodmemories.shred', 'name': '草元素减抗', 'phase': 'on_hit',
     'condition': '至少装备4件，装备者的元素战技或元素爆发命中（后台也可）', 'effect': '敌人草元素抗性降低 30%，持续 8 秒，不可叠加',
     'implementation': 'gi_simulator.equipment.artifacts.deepwood_memories.mechanics:shred'},
)
