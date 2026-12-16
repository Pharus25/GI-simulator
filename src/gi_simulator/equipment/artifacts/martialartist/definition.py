"""武人：身份、件数规则与机制索引。"""
SOURCE = 'artifact:martialartist'
KEY = 'martialartist'
IDENTITY = 10006

EFFECT_2PC = "普通攻击与重击造成的伤害提高15%。"
EFFECT_4PC = "施放元素战技后的8秒内，普通攻击和重击造成的伤害提升25%。"

ATTACK_BONUS = 15
SKILL_WINDOW_BONUS = 25
DURATION = 8

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'damage_bonus': ATTACK_BONUS}, 'damage_types': ['normal', 'charged']},
    ),
    'manual': (
        {'pieces': 4, 'stats': {'damage_bonus': SKILL_WINDOW_BONUS}, 'damage_types': ['normal', 'charged'],
         'condition': '装备者在场施放元素战技后 8 秒内，普通攻击和重击造成的伤害提升 25%；再次施放刷新持续时间。'},
    ),
}

_IMPL = 'gi_simulator.equipment.artifacts.martialartist'
MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '普通攻击与重击造成的伤害提高15%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': f'{SOURCE}.skill_window', 'name': '4件套施放战技后增伤', 'phase': 'cast',
     'condition': '至少装备4件，装备者在场施放元素战技（追加动作除外）',
     'effect': '8秒内普通攻击和重击造成的伤害提升25%，再次施放刷新持续时间（gcsim 同，未模拟顿帧延长）',
     'implementation': f'{_IMPL}.mechanics:grant_skill_window'},
)
