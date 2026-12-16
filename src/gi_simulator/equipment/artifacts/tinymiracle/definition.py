"""奇迹：身份、件数规则与机制索引。"""
SOURCE = 'artifact:tinymiracle'
KEY = 'tinymiracle'
IDENTITY = 10004

EFFECT_2PC = "所有元素抗性提高20%。"
EFFECT_4PC = "受到某个元素类型的伤害后，相应的抗性提升30%，持续10秒。该效果每10秒只能触发一次。"

ALL_RESISTANCE = 20
HIT_RESISTANCE = 30
DURATION = 10  # 秒；冷却同为 10 秒，生效期间即冷却期间
ELEMENTS = ('pyro', 'hydro', 'electro', 'cryo', 'anemo', 'geo', 'dendro')
WINDOW_KEY = 'tinymiracle.window'

ARTIFACT_RULES = {
    'automatic': (),
    'manual': (
        {'pieces': 2, 'stats': {}, 'damage_types': [],
         'condition': '所有元素抗性提高 20%（不含物理）；只作用于装备者受到的伤害（incoming_damage 按 incoming_element 换算）。'},
        {'pieces': 4, 'stats': {}, 'damage_types': [],
         'condition': '受到某元素的伤害后，该元素抗性再提升 30%，持续 10 秒，10 秒一次；本次受到的伤害不享受'
                      '（gcsim 未实现该套装）。'},
    ),
}

_IMPL = 'gi_simulator.equipment.artifacts.tinymiracle'
MECHANISMS = (
    {'id': f'{SOURCE}.all_resistance', 'name': '2件套元素抗性', 'phase': 'incoming_damage',
     'condition': '至少装备2件，装备者受到元素伤害',
     'effect': '所有元素抗性提高20%（自身基础抗性按 0%，与其他抗性提升相加后按抗性乘区换算）',
     'implementation': f'{_IMPL}.mechanics:resistance_bonus'},
    {'id': f'{SOURCE}.hit_resistance', 'name': '4件套受击元素抗性', 'phase': 'health',
     'condition': '至少装备4件，装备者受到元素伤害且不在上一次触发后的10秒内',
     'effect': '该元素抗性提升30%，持续10秒（之后的受击才享受）',
     'implementation': f'{_IMPL}.mechanics:on_health_events'},
)
