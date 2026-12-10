"""乐园遗落之花：身份、件数规则与机制索引。"""
SOURCE = 'artifact:flowerofparadiselost'
KEY = 'flowerofparadiselost'
IDENTITY = 15028

EFFECT_2PC = "元素精通提高80点。"
EFFECT_4PC = ("装备者绽放、超绽放、烈绽放反应造成的伤害提升40%，造成的月绽放反应伤害提升10%。此外，装备者触发绽放、超绽放、"
              "烈绽放、月绽放后，上述效果带来的加成提升25%，该效果持续10秒，至多叠加4次，每1秒至多触发一次。装备者处于队伍后台时依然能触发该效果。")
MASTERY = 80
BLOOM_BONUS = 40
LUNAR_BONUS = 10
STACK_RATIO = 25
STACK_DURATION = 10
MAX_STACKS = 4
INTERVAL = 1

ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'elemental_mastery': MASTERY}, 'damage_types': []},),
    'manual': ({'pieces': 4, 'stats': {}, 'damage_types': [],
                'condition': '装备者绽放类伤害 +40%、月绽放 +10%；触发这些反应后每层再 +25%（10 秒，至多 4 层，1 秒一次）。'},),
}

MECHANISMS = (
    {'id': 'artifact:flowerofparadiselost.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect',
     'condition': '至少装备2件', 'effect': '元素精通提高80点', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': 'artifact:flowerofparadiselost.bonus', 'name': '绽放类增伤', 'phase': 'collect',
     'condition': '至少装备4件，装备者参与的绽放 / 超绽放 / 烈绽放 / 月绽放伤害', 'effect': '伤害提升 40% / 10%，每层再提升该加成的 25%',
     'implementation': 'gi_simulator.equipment.artifacts.flower_of_paradise_lost.mechanics:collect_buffs'},
    {'id': 'artifact:flowerofparadiselost.stacks', 'name': '叠层', 'phase': 'event',
     'condition': '装备者触发绽放、超绽放、烈绽放或月绽放，1 秒一次', 'effect': '叠加一层（至多 4 层，共用 10 秒持续时间）',
     'implementation': 'gi_simulator.equipment.artifacts.flower_of_paradise_lost.mechanics:gain_stack'},
)
