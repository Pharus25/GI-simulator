"""冒险家：身份、件数规则与机制索引。"""
SOURCE = 'artifact:adventurer'
KEY = 'adventurer'
IDENTITY = 10010

EFFECT_2PC = "生命值上限提高1000点。"
EFFECT_4PC = "开启各类宝箱后的5秒内，持续恢复30%生命值。"

FLAT_HP = 1000

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'flat_hp': FLAT_HP}, 'damage_types': []},
    ),
    'manual': (
        {'pieces': 4, 'stats': {}, 'damage_types': [],
         'condition': '开启宝箱后 5 秒内持续恢复 30% 生命值；不模拟宝箱，不触发（gcsim 未实现该套装）。'},
    ),
}

MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '生命值上限提高1000点', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
)
