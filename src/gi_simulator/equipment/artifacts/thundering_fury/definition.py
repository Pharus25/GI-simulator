"""如雷的盛怒：身份、件数规则与机制索引。"""
SOURCE = 'artifact:thunderingfury'
KEY = 'thunderingfury'
IDENTITY = 15005

EFFECT_2PC = "获得15%雷元素伤害加成。"
EFFECT_4PC = ("超载、感电、超导、超绽放反应造成的伤害提升40%，超激化反应带来的伤害提升提高20%，月感电、星超导反应造成的伤害提升20%。"
              "触发上述元素反应或原激化反应时，元素战技冷却时间减少1秒。该效果每0.8秒最多触发一次。")

ELECTRO_BONUS = 15
TRANSFORMATIVE_BONUS = 40
AGGRAVATE_BONUS = 20
LUNAR_STELLAR_BONUS = 20
COOLDOWN_REDUCTION = 1
INTERVAL = .8
# 冷却缩减的触发反应（gcsim：装备者在场时由自己触发）。
COOLDOWN_REACTIONS = frozenset(('overloaded', 'electro_charged', 'superconduct', 'hyperbloom', 'aggravate', 'quicken',
                                'lunar_charged', 'stellar_conduct'))

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'elemental_damage_bonus': {'electro': ELECTRO_BONUS}}, 'damage_types': []},
    ),
    'manual': (
        {'pieces': 4, 'stats': {}, 'damage_types': [],
         'condition': '常驻：超载、感电、超导、超绽放伤害提高 40%，超激化加成提高 20%，月感电、星超导伤害提高 20%（反应修正）。'},
        {'pieces': 4, 'stats': {}, 'damage_types': [],
         'condition': '装备者在场触发上述反应或原激化：元素战技冷却时间减少 1 秒，0.8 秒一次（按帧战斗）。'},
    ),
}

MECHANISMS = (
    {'id': 'artifact:thunderingfury.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '雷元素伤害加成15%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': 'artifact:thunderingfury.reactions', 'name': '反应伤害提升', 'phase': 'collect', 'condition': '装备4件',
     'effect': '超载、感电、超导、超绽放伤害提高 40%；超激化加成提高 20%；月感电、星超导伤害提高 20%',
     'implementation': 'gi_simulator.equipment.artifacts.thundering_fury.mechanics:collect_passive_buffs'},
    {'id': 'artifact:thunderingfury.cooldown', 'name': '元素战技冷却缩减', 'phase': 'battle',
     'condition': '装备4件，装备者在场触发上述反应或原激化（0.8 秒一次）', 'effect': '元素战技冷却时间减少 1 秒',
     'implementation': 'gi_simulator.equipment.artifacts.thundering_fury.battle:on_event'},
)
