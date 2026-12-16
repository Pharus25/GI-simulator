"""守护之心：身份、件数规则与机制索引。"""
SOURCE = 'artifact:defenderswill'
KEY = 'defenderswill'
IDENTITY = 10003

EFFECT_2PC = "防御力提高30%。"
EFFECT_4PC = "队伍里每有不同一种元素类型的自己的角色，自身获得30%相应的元素抗性。"

DEFENSE_BONUS = 30
RESISTANCE = 30

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'defense_percent': DEFENSE_BONUS}, 'damage_types': []},
    ),
    'manual': (
        {'pieces': 4, 'stats': {}, 'damage_types': [],
         'condition': '队伍中每有一种元素类型的角色，装备者获得 30% 该元素的抗性；只作用于装备者受到的伤害'
                      '（incoming_damage 按 incoming_element 换算，gcsim 未实现）。'},
    ),
}

_IMPL = 'gi_simulator.equipment.artifacts.defenderswill'
MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '防御力提高30%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': f'{SOURCE}.party_resistance', 'name': '4件套队伍元素抗性', 'phase': 'incoming_damage',
     'condition': '至少装备4件，装备者受到的伤害的元素与某名队伍角色的元素相同',
     'effect': '该元素抗性提升30%（与其他抗性提升相加后按抗性乘区换算受到的伤害，自身基础抗性按 0%）',
     'implementation': f'{_IMPL}.mechanics:party_resistance'},
)
