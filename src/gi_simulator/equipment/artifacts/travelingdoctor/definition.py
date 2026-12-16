"""游医：身份、件数规则与机制索引。"""
SOURCE = 'artifact:travelingdoctor'
KEY = 'travelingdoctor'
IDENTITY = 10013

EFFECT_2PC = "角色受到的治疗效果提高20%。"
EFFECT_4PC = "施放元素爆发时，恢复20%生命值。"

INCOMING_HEALING_BONUS = 20
BURST_HEAL = 20  # 生命值上限的百分比

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'incoming_healing_bonus': INCOMING_HEALING_BONUS}, 'damage_types': []},
    ),
    'manual': (
        {'pieces': 4, 'stats': {}, 'damage_types': [],
         'condition': '施放元素爆发时，按装备者生命值上限的 20% 恢复装备者自身生命值（按帧战斗在施放时自动结算；'
                      '显式接口用 mechanics.burst_heal_effects()）。'},
    ),
}

_IMPL = 'gi_simulator.equipment.artifacts.travelingdoctor'
MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '角色受到的治疗效果提高20%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': f'{SOURCE}.burst_heal', 'name': '4件套施放爆发治疗', 'phase': 'cast',
     'condition': '至少装备4件，装备者施放元素爆发（追加动作除外；gcsim 未实现该套装）',
     'effect': '恢复装备者生命值上限20%的生命值（享受治疗加成与受治疗加成）',
     'implementation': f'{_IMPL}.battle:sample_cast'},
)
