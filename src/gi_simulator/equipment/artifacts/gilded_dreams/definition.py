"""饰金之梦：身份、件数规则与机制索引。"""
SOURCE = 'artifact:gildeddreams'
KEY = 'gildeddreams'
IDENTITY = 15026

EFFECT_2PC = "元素精通提高80点。"
EFFECT_4PC = ("触发元素反应后的8秒内，会根据队伍内其他角色的元素类型，使装备者获得强化：队伍中每存在1个和装备者同类元素的角色，"
              "攻击力提升14%；每存在1个和装备者不同元素类型的角色，元素精通提升50点。上述每类效果至多计算3个角色。"
              "该效果每8秒至多触发一次。装备者处于队伍后台时，依然能触发该效果。")
MASTERY = 80
ATTACK_PER_SAME = 14
MASTERY_PER_OTHER = 50
MAX_COUNT = 3
DURATION = 8

ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'elemental_mastery': MASTERY}, 'damage_types': []},),
    'manual': ({'pieces': 4, 'stats': {}, 'damage_types': [],
                'condition': '装备者触发元素反应后 8 秒内：每名同元素队友攻击力 +14%，每名异元素队友元素精通 +50（各至多 3 名；8 秒一次）。'},),
}

MECHANISMS = (
    {'id': 'artifact:gildeddreams.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect',
     'condition': '至少装备2件', 'effect': '元素精通提高80点', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': 'artifact:gildeddreams.window', 'name': '反应后强化', 'phase': 'event / collect',
     'condition': '至少装备4件，装备者触发元素反应（后台也可），8 秒一次', 'effect': '按队友元素构成提升攻击力与元素精通，持续 8 秒',
     'implementation': 'gi_simulator.equipment.artifacts.gilded_dreams.mechanics:collect_buffs'},
)
