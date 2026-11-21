"""晨星与月的晓歌：身份、件数规则与机制索引。"""
SOURCE = 'artifact:aubadeofmorningstarandmoon'
KEY = 'aubadeofmorningstarandmoon'
IDENTITY = 15043

EFFECT_2PC = "元素精通提高80点。"
EFFECT_4PC = ("装备者处于队伍后台时，造成的月曜反应伤害提升20%；队伍的月兆等级至少为满辉时，造成的月曜反应伤害进一步提升40%。"
              "上述效果将在装备者位于场上3秒后移除。")

MASTERY = 80
OFF_FIELD_BONUS = 20
GLEAM_BONUS = 40
ON_FIELD_GRACE = 3

ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'elemental_mastery': MASTERY}, 'damage_types': []},),
    'manual': (
        {'pieces': 4, 'stats': {}, 'damage_types': [],
         'condition': '装备者在后台（或登场后 3 秒内）时，其月曜反应伤害提升 20%，满辉时再提升 40%。'},
    ),
}

MECHANISMS = (
    {'id': 'artifact:aubadeofmorningstarandmoon.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect',
     'condition': '至少装备2件', 'effect': '元素精通提高80点',
     'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': 'artifact:aubadeofmorningstarandmoon.lunar', 'name': '后台月曜增伤', 'phase': 'prepare_reaction_damage',
     'condition': '至少装备4件，装备者在后台，或登场未满 3 秒',
     'effect': '装备者参与的月曜反应伤害提升 20%；满辉时再提升 40%',
     'implementation': 'gi_simulator.equipment.artifacts.aubade_of_morningstar_and_moon.mechanics:lunar_modifiers'},
    {'id': 'artifact:aubadeofmorningstarandmoon.grace', 'name': '登场 3 秒', 'phase': 'switch / expiry',
     'condition': '装备者登场；离场或登场满 3 秒', 'effect': '登场后 3 秒内保留增伤，之后移除',
     'implementation': 'gi_simulator.equipment.artifacts.aubade_of_morningstar_and_moon.mechanics:on_switch'},
)
