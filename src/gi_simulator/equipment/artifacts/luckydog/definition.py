"""幸运儿：身份、件数规则与机制索引。"""
SOURCE = 'artifact:luckydog'
KEY = 'luckydog'
IDENTITY = 10011

EFFECT_2PC = "防御力提高100点。"
EFFECT_4PC = "拾取摩拉时，恢复300点生命值。"

FLAT_DEFENSE = 100

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'flat_defense': FLAT_DEFENSE}, 'damage_types': []},
    ),
    'manual': (
        {'pieces': 4, 'stats': {}, 'damage_types': [],
         'condition': '拾取摩拉时恢复 300 点生命值；不模拟拾取摩拉，不触发（gcsim 未实现该套装）。'},
    ),
}

MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '防御力提高100点', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
)
